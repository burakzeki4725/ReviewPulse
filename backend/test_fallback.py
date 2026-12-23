import json
from types import SimpleNamespace
from unittest.mock import Mock, patch

from google.genai import errors

from .schemas import Review
from .services.review_analyzer import analyze_batch


# Retain the original Flash-first recovery case alongside the production-order test.
@patch(
    "backend.services.review_analyzer.MODEL_NAMES",
    ["gemini-3.5-flash", "gemini-3.5-flash-lite", "gemini-3.6-flash"],
)
def test_fallback():

    reviews = [
        Review(
            id=1,
            rating=1,
            title="App crash",
            text="The app crashes when opening settings.",
            date="2026-12-10",
        )
    ]

    client = Mock()

    # Simulate a Gemini 503 error
    api_error = errors.ServerError(
        503,
        {
            "error": {
                "code": 503,
                "message": "Service unavailable",
                "status": "UNAVAILABLE",
            }
        },
    )

    # Simulate a successful alternative model response
    successful_response = SimpleNamespace(
        text=json.dumps(
            [
                {
                    "review_id": 1,
                    "category": "Crash/Bug",
                    "sentiment": "Negative",
                    "score": -0.9,
                    "root_cause": "Possible settings screen error.",
                }
            ]
        )
    )

    # First model fails twice.
    # Second model succeeds.
    client.models.generate_content.side_effect = [
        api_error,
        api_error,
        successful_response,
    ]

    print("Starting fallback test...\n")

    with patch("backend.services.review_analyzer.time.sleep"):
        analyses = analyze_batch(client, reviews)

    assert len(analyses) == 1

    assert analyses[0].review_id == 1

    assert analyses[0].category == "Crash/Bug"

    calls = client.models.generate_content.call_args_list

    used_models = [call.kwargs["model"] for call in calls]

    assert used_models == [
        "gemini-3.5-flash",
        "gemini-3.5-flash",
        "gemini-3.5-flash-lite",
    ]

    print("\nModels used:")

    for model in used_models:
        print(model)

    print("\nTEST 1 PASSED: API error handled")
    print("TEST 2 PASSED: Retry mechanism")
    print("TEST 3 PASSED: Alternative model selected")
    print("TEST 4 PASSED: Valid analysis returned")

    print("\nALL FALLBACK TESTS PASSED!")


if __name__ == "__main__":
    test_fallback()
