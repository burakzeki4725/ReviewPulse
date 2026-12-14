"""Validate the synthetic set offline or score a separately authorized run."""

import argparse
import json
from collections import Counter
from pathlib import Path

from .schemas import Analysis, Review
from .services.evidence import NO_ISSUE, INSUFFICIENT
from .services.review_analyzer import analyze_reviews, validate_analysis

DATA = Path(__file__).resolve().parents[1] / "data"
DATASET = DATA / "evaluation" / "synthetic_v1.json"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def load_cases():
    samples = read_json(DATA / "sample_reviews.json")
    seen_ids = {r["id"] for r in samples}
    seen_text = {r["text"].casefold().strip() for r in samples}
    cases = read_json(DATASET)
    for row in cases:
        text = row["text"].casefold().strip()
        if row["id"] in seen_ids or text in seen_text:
            raise ValueError("Duplicate or overlapping evaluation case")
        seen_ids.add(row["id"])
        seen_text.add(text)
        # Validate labels without supplying expected labels to the model.
        Analysis(
            review_id=row["id"],
            category=row["category"],
            sentiment=row["sentiment"],
            score=0,
            root_cause=row["criterion"],
        )
        if not row["keywords"] and row["criterion"] not in (
            NO_ISSUE,
            INSUFFICIENT,
        ):
            raise ValueError("Missing evidence criterion")
    return cases


def inputs(cases):
    return [
        Review(
            id=c["id"],
            rating=c["rating"],
            text=c["text"],
            date="2026-12-14",
            source="synthetic-evaluation",
        )
        for c in cases
    ]


def score(cases, predictions, judgments=None):
    expected = {c["id"] for c in cases}
    outputs = {}
    for raw in predictions:
        result = Analysis.model_validate(raw)
        validate_analysis(result)
        if result.review_id in outputs or result.review_id not in expected:
            raise ValueError("Duplicate or unknown prediction ID")
        outputs[result.review_id] = result

    total = len(cases)
    counts = {"category": 0, "sentiment": 0, "keyword_or_exact_label": 0}
    for c in cases:
        result = outputs.get(c["id"])
        if result is None:
            continue
        counts["category"] += result.category == c["category"]
        counts["sentiment"] += result.sentiment == c["sentiment"]
        text = result.root_cause.casefold()
        if c["keywords"]:
            match = all(
                any(word in text for word in alternatives)
                for alternatives in c["keywords"]
            )
        else:
            match = result.root_cause == c["criterion"]
        counts["keyword_or_exact_label"] += match

    report = {
        "total": total,
        "available": len(outputs),
        "missing_ids": sorted(expected - outputs.keys()),
        "matches": counts,
        "human_review": "Not Verified",
    }
    if judgments is None:
        return report

    review = {j["review_id"]: j for j in judgments}
    if (
        len(review) != len(judgments)
        or set(review) != expected
        or set(outputs) != expected
    ):
        raise ValueError(
            "Human scoring needs one judgment and output per case"
        )
    for key, row in review.items():
        if (
            type(row["correct"]) is not bool
            or type(row["hallucinated"]) is not bool
            or row["root_cause"] != outputs[key].root_cause
            or not row["reason"].strip()
        ):
            raise ValueError("Incomplete judgment or mismatched prediction")
    correct = sum(j["correct"] and not j["hallucinated"] for j in judgments)
    errors = sum(j["hallucinated"] for j in judgments)
    report["human_review"] = {
        "correct": correct,
        "hallucinations": errors,
        "accuracy_percent": round(100 * correct / total, 2),
        "meets_synthetic_criterion": correct / total >= 0.85 and errors == 0,
    }
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--predictions", type=Path)
    mode.add_argument(
        "--live-output",
        type=Path,
        help="Explicitly spend Gemini quota and save new predictions",
    )
    parser.add_argument("--judgments", type=Path)
    args = parser.parse_args()
    if args.judgments and not args.predictions:
        parser.error("--judgments requires --predictions")
    cases = load_cases()
    reviews = inputs(cases)
    print("Synthetic cases:", len(reviews))
    for label in ("category", "sentiment"):
        print(label, dict(Counter(c[label] for c in cases)))
    if args.live_output:
        if args.live_output.exists() or not args.live_output.parent.is_dir():
            parser.error("Use a new output path in an existing folder")
        records = [a.model_dump() for a in analyze_reviews(reviews)]
        with args.live_output.open("x", encoding="utf-8") as out:
            json.dump(records, out, indent=2)
    elif args.predictions:
        records = read_json(args.predictions)
    else:
        print(
            "Dataset validated offline. No predictions or accuracy measured."
        )
        return
    judgments = read_json(args.judgments) if args.judgments else None
    print(json.dumps(score(cases, records, judgments), indent=2))


if __name__ == "__main__":
    main()
