import csv

from fastapi.testclient import TestClient

from backend.main import DATA, app
from backend.services import pipeline
from backend.test_api import mock_analyze_reviews
from backend.tests.fixtures_d4 import owner_headers

BASE = "/api/projects/1"


def test_demo(monkeypatch):
    monkeypatch.setattr(pipeline, "analyze_reviews", mock_analyze_reviews)
    with TestClient(app, headers=owner_headers()) as client:
        assert client.get("/health").json() == {"status": "ok", "mode": "demo"}
        reviews = client.get(f"{BASE}/reviews").json()
        assert [r["id"] for r in reviews] == list(range(1, 21))
        with (DATA / "sample_reviews.csv").open(encoding="utf-8") as source:
            assert list(csv.DictReader(source)) == [
                {k: str(v) for k, v in review.items()} for review in reviews
            ]
        assert client.get(f"{BASE}/tasks").json() == []
        assert client.get(f"{BASE}/analyses").json() == []

        result = client.post(f"{BASE}/analyze").json()
        assert result["total_reviews"] == result["total_analyses"] == 20
        assert result["total_tasks"] == result["total_clusters"] == 1
        (task,) = client.get(f"{BASE}/tasks").json()
        assert task["status"] == "To Do"
        assert task["priority"] == "Critical"
        assert task["review_ids"] == [1, 2, 3]
        path = f"{BASE}/tasks/{task['id']}/status"
        assert client.patch(path, json={"status": "Resolved"}).status_code == 200
        assert client.patch(path, json={"status": "invalid"}).status_code == 422
        assert (
            client.patch(
                f"{BASE}/tasks/999/status", json={"status": "To Do"}
            ).status_code
            == 404
        )

    # A new application lifespan must preserve the board without seeding a card.
    with TestClient(app, headers=owner_headers()) as client:
        assert client.get(f"{BASE}/tasks").json() == [dict(task, status="Resolved")]
