import tempfile
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from backend.tests.fixtures_d4 import owner_headers

from backend import database
from backend.main import app
from backend.schemas import Review, Analysis


# Simulate Gemini responses
def mock_analyze_reviews(
    reviews: list[Review]
) -> list[Analysis]:

    return [
        Analysis(
            review_id=review.id,
            category="Crash/Bug",
            sentiment="Negative",
            score=-0.9,
            root_cause="Settings screen crash"
        )
        for review in reviews[:3]
    ] + [
        Analysis(
            review_id=review.id,
            category="Other",
            sentiment="Positive",
            score=0.9,
            root_cause="No issue reported"
        )
        for review in reviews[3:]
    ]


def test_api():

    original_db = database.DB

    with tempfile.TemporaryDirectory() as temp_dir:

        database.DB = Path(temp_dir) / "test_api.db"

        try:

            with patch(
                "backend.services.pipeline.analyze_reviews",
                side_effect=mock_analyze_reviews
            ):

                with TestClient(app, headers=owner_headers()) as client:

                    # Test 1: Health check
                    response = client.get("/health")

                    assert response.status_code == 200

                    print("TEST 1 PASSED: Health check")

                    # Test 2: Retrieve reviews
                    response = client.get(
                        "/api/projects/1/reviews"
                    )

                    assert response.status_code == 200

                    reviews = response.json()

                    assert len(reviews) >= 3

                    print("TEST 2 PASSED: Reviews retrieved")

                    # Test 3: Run AI pipeline
                    response = client.post(
                        "/api/projects/1/analyze"
                    )

                    assert response.status_code == 200, response.text

                    result = response.json()

                    assert result["status"] == "success"
                    assert result["total_tasks"] >= 1
                    assert result["total_analyses"] == len(reviews)

                    print("TEST 3 PASSED: AI pipeline executed")

                    # Test 4: Retrieve saved analyses
                    response = client.get(
                        "/api/projects/1/analyses"
                    )

                    assert response.status_code == 200
                    assert len(response.json()) == len(reviews)

                    print("TEST 4 PASSED: Analyses saved")

                    # Test 5: Retrieve generated tasks
                    response = client.get(
                        "/api/projects/1/tasks"
                    )

                    assert response.status_code == 200

                    tasks = response.json()

                    generated_task = result["tasks"][0]

                    task_id = generated_task["id"]

                    assert any(
                        task["id"] == task_id
                        for task in tasks
                    )

                    print("TEST 5 PASSED: Generated task retrieved")

                    # Test 6: Update task status
                    response = client.patch(
                        f"/api/projects/1/tasks/{task_id}/status",
                        json={"status": "In Progress"}
                    )

                    assert response.status_code == 200
                    assert response.json()["status"] == "In Progress"

                    print("TEST 6 PASSED: Task status updated")

                    # Test 7: Run analysis again
                    response = client.post(
                        "/api/projects/1/analyze"
                    )

                    assert response.status_code == 200

                    second_result = response.json()

                    assert second_result["tasks"][0]["id"] == task_id

                    assert (
                        second_result["tasks"][0]["status"]
                        == "In Progress"
                    )

                    response = client.get(
                        "/api/projects/1/tasks"
                    )

                    assert len(response.json()) == len(tasks)

                    print("TEST 7 PASSED: No duplicates")

                    print("\nALL API TESTS PASSED!")

        finally:

            database.DB = original_db


if __name__ == "__main__":
    test_api()