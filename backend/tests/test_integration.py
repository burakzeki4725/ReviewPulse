import pytest
from fastapi.testclient import TestClient

from backend import database
from backend.main import app
from backend.schemas import Task
from backend.services import pending, pipeline
from backend.services.review_analyzer import IncompleteAnalysis
from backend.test_api import mock_analyze_reviews
from backend.tests.fixtures_d4 import owner_headers, prepare_board

BASE = "/api/projects/1"


@pytest.mark.parametrize("origin", ["http://localhost:3000", "http://127.0.0.1:3001"])
@pytest.mark.parametrize(
    ("path", "method"),
    [
        ("analyze", "POST"),
        ("analyses/retry", "POST"),
        ("tasks/1/status", "PATCH"),
    ],
)
def test_browser_preflight(path, method, origin):
    with TestClient(app) as client:
        res = client.options(
            f"{BASE}/{path}",
            headers={
                "Origin": origin,
                "Access-Control-Request-Method": method,
                "Access-Control-Request-Headers": "content-type,authorization",
            },
        )
        assert res.status_code == 200
        assert res.headers["access-control-allow-origin"] == origin
        assert method in res.headers["access-control-allow-methods"]


def test_preflight_rejects_unlisted_origin():
    with TestClient(app) as client:
        res = client.options(
            f"{BASE}/analyze",
            headers={
                "Origin": "https://example.org",
                "Access-Control-Request-Method": "POST",
            },
        )
        assert res.status_code == 400
        assert "access-control-allow-origin" not in res.headers


def test_ambiguous_retry_keeps_queue_results_and_cards(monkeypatch):
    def unavailable(items):
        raise IncompleteAnalysis([], [r.id for r in items])

    def one_cluster(items):
        template = mock_analyze_reviews(items)[0]
        return [template.model_copy(update={"review_id": r.id}) for r in items]

    with TestClient(app, headers=owner_headers()) as client:
        cards = database.save_generated_tasks(
            [
                Task(
                    id=0,
                    category="Crash/Bug",
                    title="Crash",
                    priority="Critical",
                    review_ids=ids,
                )
                for ids in ([1, 2, 3], [4, 5, 6])
            ]
        )
        monkeypatch.setattr(pipeline, "analyze_reviews", unavailable)
        assert client.post(f"{BASE}/analyze").status_code == 503
        monkeypatch.setattr(pending, "analyze_reviews", one_cluster)
        response = client.post(f"{BASE}/analyses/retry")
        assert response.status_code == 409
        assert "Multiple existing tasks" in response.json()["detail"]
        assert database.get_tasks() == cards
        assert database.get_saved_analyses() == []
        assert pending.pending_ids() == list(range(1, 21))


def test_retry_after_restart_only_calls_missing_ids(monkeypatch):
    def partial(items):
        raise IncompleteAnalysis(mock_analyze_reviews(items[:10]), list(range(11, 21)))

    def recovered(items):
        assert [r.id for r in items] == list(range(11, 21))
        return mock_analyze_reviews(items)

    monkeypatch.setattr(pipeline, "analyze_reviews", partial)
    with TestClient(app, headers=owner_headers()) as client:
        assert client.post(f"{BASE}/analyze").status_code == 503
    monkeypatch.setattr(pending, "analyze_reviews", recovered)
    with TestClient(app, headers=owner_headers()) as client:
        assert len(client.get(f"{BASE}/analyses").json()) == 10
        assert client.get(f"{BASE}/tasks").json() == []
        result = client.post(f"{BASE}/analyses/retry").json()
        assert result["status"] == "success"
        assert result["total_analyses"] == 20
        assert result["tasks"][0]["review_ids"] == [1, 2, 3, 11, 12, 13]
        assert not pending.pending_ids()


def test_matching_task_takes_precedence_over_subset():
    prepare_board()
    larger = Task(
        id=1,
        category="UX/UI",
        title="Layout",
        priority="Low",
        review_ids=[1, 2, 3, 4],
        status="Resolved",
    )
    subset = larger.model_copy(update={"review_ids": [1, 2, 3], "status": "To Do"})
    saved = database.save_generated_tasks([larger, subset])
    reordered = larger.model_copy(
        update={"review_ids": [4, 3, 2, 1], "status": "To Do"}
    )
    (updated,) = database.save_generated_tasks([reordered])
    assert updated.id == saved[0].id and updated.status == "Resolved"
    assert database.get_tasks() == [updated, saved[1]]


def test_empty_groups_never_seed_tasks(monkeypatch):
    def no_evidence(items):
        return [
            a.model_copy(update={"root_cause": "Not enough information"})
            for a in mock_analyze_reviews(items)
        ]

    monkeypatch.setattr(pipeline, "analyze_reviews", no_evidence)
    with TestClient(app, headers=owner_headers()) as client:
        result = client.post(
            f"{BASE}/analyze", headers={"Origin": "http://localhost:3001"}
        )
        assert result.headers["access-control-allow-origin"] == "http://localhost:3001"
        assert result.json()["total_analyses"] == 20
        assert result.json()["total_tasks"] == result.json()["total_clusters"] == 0
        assert client.get(f"{BASE}/tasks").json() == []
