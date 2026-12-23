"""A1 synthetic timing harness. Mock by default. Run as a standalone process."""

import argparse
import csv
import json
import os
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from . import database, models
from .schemas import Review
from .services import pending
from .services import review_analyzer as ai
from .services.profiling import Profile

DATA_PATH = Path(__file__).resolve().parents[1] / "data" / "sample_reviews.json"
TARGET_REVIEWS = 100
TARGET_SECONDS = 15


def load_reviews(count: int) -> list[Review]:
    original = [
        Review.model_validate(r) for r in json.loads(DATA_PATH.read_text("utf-8"))
    ]
    if not original or any(r.source != "synthetic" for r in original):
        raise ValueError("Expected synthetic review fixtures")
    return [
        original[i % len(original)].model_copy(update={"id": i + 1})
        for i in range(count)
    ]


class MockClient:
    """Deterministic workload for the real parser, clusterer and SQL writes."""

    def __init__(self):
        self.models = self

    def generate_content(self, *, model, contents, config):
        rows, _ = json.JSONDecoder().raw_decode(
            contents.split("Reviews:", 1)[1].lstrip()
        )
        # Fixture labels exercise several groups. They have no accuracy meaning.
        causes = (
            "Settings crash",
            "Payment freeze",
            "Login timeout",
            "Photo upload error",
        )
        data = [
            dict(
                review_id=r["review_id"],
                category="Crash/Bug",
                sentiment="Negative",
                score=-0.8,
                root_cause=causes[r["review_id"] % len(causes)],
            )
            for r in rows
        ]
        return SimpleNamespace(text=json.dumps(data))

    def close(self):
        pass


@contextmanager
def _scratch_database(reviews):
    # Dedicated CLI process only. Never initialize the user's configured DB.
    previous = os.environ.get("DATABASE_URL")
    with TemporaryDirectory(prefix="reviewpulse-a1-") as root:
        os.environ["DATABASE_URL"] = f"sqlite:///{root}/profile.db"
        try:
            database.init_db()
            with database.get_session_local().begin() as db:
                db.add(
                    models.Project(id=1, name="A1", app_id="offline", auto_import=False)
                )
                db.flush()
                db.add_all(models.Review(**review.model_dump()) for review in reviews)
            yield
        finally:
            if previous is None:
                os.environ.pop("DATABASE_URL", None)
            else:
                os.environ["DATABASE_URL"] = previous


def run_benchmark(
    count: int,
    *,
    batch_size=ai.BATCH_SIZE,
    concurrency=ai.MAX_WORKERS,
    provider="mock",
    allow_live=False,
    model=None,
    compact=ai.DEFAULT_COMPACT,
):
    if count not in (20, 50, 100) or provider not in ("mock", "gemini"):
        raise ValueError("Unsupported benchmark configuration")
    if provider == "gemini" and (not allow_live or not os.getenv("GEMINI_API_KEY")):
        raise ValueError("Live mode needs explicit approval and a server-side key")

    profile = Profile(
        batch_size,
        concurrency,
        MockClient if provider == "mock" else None,
        model=model,
        compact=compact,
    )
    reviews = load_reviews(count)
    expected = {r.id for r in reviews}
    result = None
    with _scratch_database(reviews):
        try:
            with profile.capture():
                result = pending.run_project_analysis(reviews)
        except ai.IncompleteAnalysis:
            # The normal coordinator committed successes and queued missing IDs.
            pass

        saved = database.get_saved_analyses()
        saved_ids = {a.review_id for a in saved}
        queued = set(pending.pending_ids())
        cards = database.get_tasks()
        if (
            saved_ids & queued
            or saved_ids | queued != expected
            or len(saved) != len(saved_ids)
            or (result is None and cards)
        ):
            raise RuntimeError("Persistence verification failed")

    report = profile.report()
    complete = (
        result is not None
        and not queued
        and len(saved) == count
        and [a.review_id for a in result["analyses"]] == [r.id for r in reviews]
    )
    verdict = "not_evaluated"
    if provider == "gemini" and count == TARGET_REVIEWS:
        verdict = (
            "pass"
            if complete and report["wall"]["compute_ms"] <= TARGET_SECONDS * 1000
            else "fail"
        )
    return dict(
        report,
        review_count=count,
        saved=len(saved),
        pending=len(queued),
        complete=complete,
        clusters=result["total_clusters"] if result else None,
        tasks=len(cards),
        nfr_3=verdict,
    )


def _write_csv(path, rows):
    fields = dict.fromkeys(k for row in rows for k in row)
    with path.open("x", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(fields))
        writer.writeheader()
        writer.writerows(rows)


def export_report(report, directory):
    directory.mkdir(parents=True, exist_ok=False)
    with (directory / "profile.json").open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
    summary = {
        k: v for k, v in report.items() if k not in ("batches", "wall", "worker_sums")
    }
    for group in ("wall", "worker_sums"):
        summary.update({f"{group}_{k}": v for k, v in report[group].items()})
    _write_csv(directory / "summary.csv", [summary])
    batches, attempts = [], []
    for batch in report["batches"]:
        batches.append({k: v for k, v in batch.items() if k != "attempts"})
        for n, a in enumerate(batch["attempts"], 1):
            attempts.append(dict(batch=batch["batch"], attempt=n, **a))
    _write_csv(directory / "batches.csv", batches)
    _write_csv(directory / "attempts.csv", attempts)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=int, choices=(20, 50, 100), default=20)
    parser.add_argument(
        "--batch-size", type=int, choices=(10, 20, 25), default=ai.BATCH_SIZE
    )
    parser.add_argument(
        "--concurrency", type=int, choices=(1, 2, 3), default=ai.MAX_WORKERS
    )
    parser.add_argument("--provider", choices=("mock", "gemini"), default="mock")
    parser.add_argument(
        "--model",
        choices=ai.MODEL_NAMES,
        help="Pin a benchmark model without cross-model fallback",
    )
    parser.add_argument(
        "--compact",
        action=argparse.BooleanOptionalAction,
        default=ai.DEFAULT_COMPACT,
        help="Use compact formatting (default). Use --no-compact for the original prompt.",
    )
    parser.add_argument(
        "--allow-live", action="store_true", help="Permit Gemini quota usage"
    )
    parser.add_argument("--output", type=Path, default=Path("benchmark-results"))
    args = parser.parse_args(argv)
    if args.provider == "gemini" and not (
        args.allow_live and os.getenv("GEMINI_API_KEY")
    ):
        parser.error("Gemini requires --allow-live and GEMINI_API_KEY")
    if args.allow_live and args.provider != "gemini":
        parser.error("--allow-live requires --provider gemini")

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    name = (
        f"{args.provider}-{args.count}-b{args.batch_size}-c{args.concurrency}-{stamp}"
    )
    try:
        report = run_benchmark(
            args.count,
            batch_size=args.batch_size,
            concurrency=args.concurrency,
            provider=args.provider,
            allow_live=args.allow_live,
            model=args.model,
            compact=args.compact,
        )
        export_report(report, args.output / name)
    except Exception:
        # Provider exceptions and SQL diagnostics may contain request payloads.
        parser.exit(
            1,
            "Benchmark failed. Check configuration, storage and provider availability.\n",
        )
    print(
        f"{name} | saved {report['saved']}/{args.count} | pending {report['pending']} "
        f"| requests {report['requests']} | NFR-3 {report['nfr_3']}"
    )
    for group in ("wall", "worker_sums"):
        print(group, " ".join(f"{k}={v:.3f}" for k, v in report[group].items()))
    return 0 if report["complete"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
