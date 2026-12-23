import json
from unittest.mock import Mock

import pytest
from pydantic import ValidationError

from backend.schemas import Review, Analysis
from backend.services.review_analyzer import analyze_batch, validate_analysis
from backend.services.clustering import cluster_reviews
from backend.services.task_generator import generate_tasks


def complaint(cause):
    return Analysis(
        review_id=1,
        category="Crash/Bug",
        sentiment="Negative",
        score=-0.5,
        root_cause=cause,
    )


def test_vague_complaint():
    client = Mock()
    client.models.generate_content.return_value.text = json.dumps(
        [complaint(" NOT enough   information. ").model_dump()]
    )
    review = Review(id=1, rating=2, text="Broken", date="2026-12-01")
    result = analyze_batch(client, [review])
    assert result[0].root_cause == "Not enough information"
    prompt = client.models.generate_content.call_args.kwargs["contents"]
    assert '"Not enough information"' in prompt


@pytest.mark.parametrize(
    "cause",
    [
        "Not enough information",
        "NO ISSUE REPORTED.",
        " not enough   information! ",
        " ",
    ],
)
def test_placeholder_never_creates_a_task(cause):
    reviews = [
        Review(id=i, text="Bad", rating=1, date="2026-12-01") for i in range(3)
    ]
    results = [
        complaint(cause).model_copy(update={"review_id": i}) for i in range(3)
    ]
    assert cluster_reviews(results) == []
    assert generate_tasks(reviews, results, [[0, 1, 2]]) == []


def test_evidence_boundaries():
    validate_analysis(complaint("x" * 200))
    with pytest.raises(ValidationError):
        complaint("x" * 201)
    for cause in ("", "  ", "No issue reported", "Not enough information."):
        with pytest.raises(ValueError):
            validate_analysis(complaint(cause))
    praise = complaint("No issue reported").model_copy(
        update={"category": "Other", "sentiment": "Positive", "score": 0.7}
    )
    validate_analysis(praise)
    with pytest.raises(ValueError):
        validate_analysis(
            praise.model_copy(update={"category": "Feature Request"})
        )
