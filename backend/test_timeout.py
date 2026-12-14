
import json
import httpx

from unittest.mock import MagicMock, call, patch

from .schemas import Review
from .services import review_analyzer


def test_timeout():

    print("\nStarting timeout test...\n")

    review = Review(
        id=1,
        rating=1,
        title="Settings crash",
        text="The app crashes when opening settings.",
        date="2026-12-01",
        app_version="1.2",
        country="TR",
        source="synthetic"
    )

    response = MagicMock()

    response.text = json.dumps([
        {
            "review_id": 1,
            "category": "Crash/Bug",
            "sentiment": "Negative",
            "score": -0.9,
            "root_cause": "Possible settings initialization error."
        }
    ])

    client = MagicMock()

    client.models.generate_content.side_effect = [
        httpx.ReadTimeout("Simulated timeout"),
        httpx.ReadTimeout("Simulated timeout"),
        response
    ]

    with patch.object(
        review_analyzer.time,
        "sleep"
    ) as mock_sleep:

        results = review_analyzer.analyze_batch(
            client,
            [review]
        )

    calls = client.models.generate_content.call_args_list

    models_used = [
        call.kwargs["model"]
        for call in calls
    ]

    assert len(calls) == 3

    print("TEST 1 PASSED: Timeout handled")

    assert models_used[:2] == [
        review_analyzer.MODEL_NAMES[0],
        review_analyzer.MODEL_NAMES[0]
    ]

    assert mock_sleep.call_args_list == [
        call(review_analyzer.RETRY_DELAY),
        call(2 * review_analyzer.RETRY_DELAY)
    ]

    print("TEST 2 PASSED: Retry mechanism")

    assert models_used[2] == (
        review_analyzer.MODEL_NAMES[1]
    )

    print("TEST 3 PASSED: Fallback model selected")

    assert len(results) == 1
    assert results[0].review_id == 1
    assert results[0].category == "Crash/Bug"

    print("TEST 4 PASSED: Valid analysis returned")

    print("\nALL TIMEOUT TESTS PASSED!")


if __name__ == "__main__":
    test_timeout()
