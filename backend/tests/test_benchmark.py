"""A1 CLI, real SQLite and simulated provider boundary."""

import csv
import json
import os

import pytest

from backend import benchmark_ai as bench
from backend import database
from backend.services import pending, profiling
from backend.services import review_analyzer as ai


@pytest.mark.parametrize(
    "count,size,workers",
    [(n, b, c) for n in (20, 50, 100) for b, c in ((10, 2), (20, 2), (25, 2), (20, 3))],
)
def test_matrix_offline(count, size, workers, monkeypatch, tmp_path):
    existing = tmp_path / "keep.db"
    existing.write_bytes(b"untouched")
    url = f"sqlite:///{existing}"
    monkeypatch.setenv("DATABASE_URL", url)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    r = bench.run_benchmark(count, batch_size=size, concurrency=workers)
    assert os.environ["DATABASE_URL"] == url and existing.read_bytes() == b"untouched"
    assert r["provider"] == "mock" and r["nfr_3"] == "not_evaluated"
    assert r["complete"] and r["saved"] == count and r["pending"] == 0
    assert r["clusters"] == r["tasks"] == 4
    assert r["requests"] == (count + size - 1) // size
    assert r["workers"] == min(workers, r["requests"])
    assert [b["reviews"] for b in r["batches"]] == [
        min(size, count - i) for i in range(0, count, size)
    ]
    assert all(b["tokens_reported"] is None for b in r["batches"])
    wall = r["wall"]
    assert wall["total_pipeline_ms"] >= wall["compute_ms"] + wall["persistence_ms"]
    assert (
        wall["compute_ms"] >= wall["analysis_ms"] >= wall["batch_preparation_ms"] >= 0
    )
    assert wall["clustering_ms"] > 0 and wall["task_generation_ms"] > 0
    assert wall["persistence_ms"] > 0
    for field in (
        "prompt_ms",
        "pii_masking_ms",
        "request_ms",
        "parse_ms",
        "validation_ms",
    ):
        assert r["worker_sums"][field] > 0


def test_partial_failure_and_retry_preserve_success(monkeypatch):
    class Outage(bench.MockClient):
        def generate_content(self, **kwargs):
            response = super().generate_content(**kwargs)
            if json.loads(response.text)[0]["review_id"] == 11:
                raise TimeoutError("hidden")
            return response

    waits = []
    monkeypatch.setattr(ai.time, "sleep", waits.append)
    rows = bench.load_reviews(20)
    with bench._scratch_database(rows):
        profile = profiling.Profile(10, 2, Outage)
        with pytest.raises(ai.IncompleteAnalysis), profile.capture():
            pending.run_project_analysis(rows)
        assert profiling.current() is None
        r = profile.report()
        assert waits == [2, 4, 8] and "hidden" not in json.dumps(r)
        assert r["requests"] == 5
        assert [b["status"] for b in r["batches"]] == ["success", "failed"]
        assert all(a["error_kind"] == "timeout" for a in r["batches"][1]["attempts"])
        assert "persistence_ms" in r["wall"] and "clustering_ms" not in r["wall"]
        first = database.get_saved_analyses()
        assert [a.review_id for a in first] == list(range(1, 11))
        assert pending.pending_ids() == list(range(11, 21))
        assert database.get_tasks() == []
        retry = profiling.Profile(10, 2, bench.MockClient)
        with retry.capture():
            result = pending.run_project_analysis(rows, retry_only=True)
        assert result["total_analyses"] == 20 and result["total_tasks"] == 4
        assert pending.pending_ids() == []
        assert database.get_saved_analyses()[:10] == first
        assert retry.report()["requests"] == 1
        assert retry.batches[0]["reviews"] == 10

    monkeypatch.setattr(bench, "MockClient", Outage)
    report = bench.run_benchmark(20, batch_size=10)
    assert not report["complete"] and report["saved"] == report["pending"] == 10
    assert not report["tasks"]


def test_report_is_safe_and_round_trips(monkeypatch, tmp_path, capsys):
    monkeypatch.setenv("GEMINI_API_KEY", "dummy-secret-canary")
    monkeypatch.setattr(ai, "BATCH_SIZE", 10)  # Exercise two CSV batch rows.
    original = bench.load_reviews(20)
    original[0] = original[0].model_copy(
        update={
            "reviewer_nickname": "SensitiveName",
            "title": "secret-title",
            "text": "SensitiveName test@example.org private-text",
        }
    )
    monkeypatch.setattr(bench, "load_reviews", lambda count: original)
    assert bench.main(["--output", str(tmp_path)]) == 0
    (directory,) = tmp_path.iterdir()
    text = capsys.readouterr().out + "".join(f.read_text() for f in directory.iterdir())
    for value in (
        "dummy-secret-canary",
        "test@example.org",
        "SensitiveName",
        "private-text",
        "secret-title",
        "Settings crash",
        "root_cause",
    ):
        assert value not in text
    parsed = json.loads((directory / "profile.json").read_text())
    for name, expected in (("summary", 1), ("batches", 2), ("attempts", 2)):
        with (directory / f"{name}.csv").open() as f:
            data = list(csv.DictReader(f))
        assert len(data) == expected
        if name == "summary":
            assert (
                float(data[0]["wall_total_pipeline_ms"])
                == parsed["wall"]["total_pipeline_ms"]
            )
    with pytest.raises(FileExistsError):
        bench.export_report(parsed, directory)


def test_live_guard_and_stubbed_adapter(monkeypatch):
    with pytest.raises(SystemExit):
        bench.main(["--provider", "gemini"])
    with pytest.raises(ValueError):
        bench.run_benchmark(20, provider="gemini")
    monkeypatch.delenv("GEMINI_API_KEY")
    with pytest.raises(ValueError):
        bench.run_benchmark(20, provider="gemini", allow_live=True)

    # Replace the network boundary entirely. No SDK client is constructed.
    monkeypatch.setenv("GEMINI_API_KEY", "offline-only")
    monkeypatch.setattr(ai, "_gemini_client", lambda key: bench.MockClient())
    report = bench.run_benchmark(20, provider="gemini", allow_live=True, batch_size=10)
    assert report["complete"] and report["nfr_3"] == "not_evaluated"
    assert report["requests"] == 2


def test_release_defaults_persist_all_batches():
    report = bench.run_benchmark(100)
    assert report["complete"] and report["saved"] == 100 and report["pending"] == 0
    assert report["requests"] == 5 and report["workers"] == 2
    assert report["wall"]["persistence_ms"] > 0 and report["nfr_3"] == "not_evaluated"
    assert all(
        b["compact"] and b["reviews"] == 20 and b["models"] == "gemini-3.5-flash-lite"
        for b in report["batches"]
    )
