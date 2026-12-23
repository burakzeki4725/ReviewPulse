"""One focused, executable API case per method and route. No external inference."""

import pytest
from fastapi.testclient import TestClient

from backend.main import app
from backend.services import pending
from backend.services import review_analyzer as ai
from backend.test_api import mock_analyze_reviews
from backend.tests.fixtures_d4 import owner_headers

P = "/api/projects/1"


@pytest.fixture
def api(monkeypatch):
    def one_issue(key, number, rows):
        return mock_analyze_reviews(rows)

    monkeypatch.setattr(ai, "process_batch", one_issue)
    with TestClient(app, headers=owner_headers()) as client:
        yield client


def test_a01_health(api):
    res = api.get("/health")
    assert res.status_code == 200 and res.json() == {"status": "ok", "mode": "demo"}
    assert api.post("/health").status_code == 405


def test_a02_reviews(api):
    res = api.get(P + "/reviews")
    assert res.status_code == 200
    assert [r["id"] for r in res.json()] == list(range(1, 21))
    assert all(
        r["source"] == "synthetic" and "reviewer_nickname" not in r for r in res.json()
    )
    assert api.get("/api/projects/99/reviews").status_code == 404


def test_a03_tasks(api, monkeypatch):
    # D4's mock labels the first three rows in each of two groups as crashes.
    monkeypatch.setattr(ai, "BATCH_SIZE", 10)
    assert api.get(P + "/tasks").json() == []
    result = api.post(P + "/analyze").json()
    res = api.get(P + "/tasks")
    assert res.status_code == 200 and res.json() == result["tasks"]
    assert len(res.json()) == 1 and res.json()[0]["review_ids"] == [1, 2, 3, 11, 12, 13]
    # POST is now a supported method. Empty requests must fail without a write.
    assert api.post(P + "/tasks").status_code == 422
    assert api.delete(P + "/tasks").status_code == 405
    assert api.get(P + "/tasks").json() == res.json()


def test_a04_move(api):
    task = api.post(P + "/analyze").json()["tasks"][0]
    path = P + f"/tasks/{task['id']}/status"
    assert api.patch(path, json={"status": "Resolved"}).status_code == 200
    for invalid in ({}, {"status": "Done"}, {"status": None}):
        assert api.patch(path, json=invalid).status_code == 422
    assert (
        api.patch(P + "/tasks/999/status", json={"status": "To Do"}).status_code == 404
    )
    assert api.get(P + "/tasks").json() == [dict(task, status="Resolved")]


def test_a05_analyze(api, monkeypatch):
    with pending._run_lock:
        assert api.post(P + "/analyze").status_code == 409
    res = api.post(P + "/analyze")
    assert res.status_code == 200 and res.json()["total_analyses"] == 20
    monkeypatch.delenv("GEMINI_API_KEY")
    failed = api.post(P + "/analyze")
    assert failed.status_code == 503 and "offline-only" not in failed.text
    assert api.get(P + "/tasks").json() == res.json()["tasks"]


def test_a06_analyses(api):
    assert api.get(P + "/analyses").json() == []
    expected = api.post(P + "/analyze").json()["analyses"]
    saved = api.get(P + "/analyses")
    assert saved.status_code == 200 and saved.json() == expected
    assert [a["review_id"] for a in expected] == list(range(1, 21))
    assert api.get("/api/projects/2/analyses").status_code == 404


def test_a07_pending(api, monkeypatch):
    monkeypatch.setattr(ai, "BATCH_SIZE", 10)  # Keep the D4 two-batch outage scenario.

    def fail_second(key, number, rows):
        if number == 2:
            raise TimeoutError()
        return mock_analyze_reviews(rows)

    monkeypatch.setattr(ai, "process_batch", fail_second)
    assert api.post(P + "/analyze").status_code == 503
    res = api.get(P + "/analyses/pending")
    assert res.status_code == 200
    assert res.json()["pending_review_ids"] == list(range(11, 21))
    assert len(api.get(P + "/analyses").json()) == 10
    assert api.get(P + "/tasks").json() == []


def test_a08_retry(api, monkeypatch):
    retry = P + "/analyses/retry"
    assert api.post(retry).json() == {"status": "idle", "pending_review_ids": []}
    with monkeypatch.context() as temp:
        temp.delenv("GEMINI_API_KEY")
        assert api.post(P + "/analyze").status_code == 503
    with pending._run_lock:
        assert api.post(retry).status_code == 409
    res = api.post(retry)
    assert res.status_code == 200 and res.json()["total_analyses"] == 20
    assert api.get(P + "/analyses/pending").json()["pending_review_ids"] == []


def test_release_task_sources_in_single_production_batch(monkeypatch):
    from backend.benchmark_ai import MockClient

    calls = []

    class Capture(MockClient):
        def generate_content(self, **kwargs):
            calls.append(kwargs["model"])
            return super().generate_content(**kwargs)

    monkeypatch.setattr(ai, "_gemini_client", lambda key: Capture())
    with TestClient(app, headers=owner_headers()) as client:
        result = client.post(P + "/analyze")
        assert result.status_code == 200 and result.json()["total_analyses"] == 20
        assert calls == ["gemini-3.5-flash-lite"]
        saved = client.get(P + "/tasks").json()
        assert saved == result.json()["tasks"]
        assert sorted(card["review_ids"] for card in saved) == [
            list(range(i, 21, 4)) for i in range(1, 5)
        ]
        assert client.get(P + "/analyses/pending").json()["pending_review_ids"] == []
