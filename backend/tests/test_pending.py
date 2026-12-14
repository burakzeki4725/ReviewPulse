import json
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from backend import database
from backend.main import app, reviews
from backend.schemas import Analysis, Review
from backend.services import pending, review_analyzer as ai

BASE = "/api/projects/1/"
QUEUE = BASE + "analyses/pending"
RETRY = BASE + "analyses/retry"


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB", tmp_path / "pending.db")
    monkeypatch.setenv("GEMINI_API_KEY", "offline")
    with TestClient(app) as c:
        yield c


def test_partial_run_then_recover_across_batches(client, monkeypatch):
    calls = []
    fail_from = 2

    def batch(key, number, items):
        calls.append([r.id for r in items])
        if number >= fail_from:
            raise RuntimeError("synthetic provider outage")
        return [
            Analysis(
                review_id=r.id,
                category="Crash/Bug",
                score=-1,
                sentiment="Negative",
                root_cause="Upload hangs",
            )
            for r in items
        ]

    monkeypatch.setattr(ai, "process_batch", batch)
    monkeypatch.setattr(ai, "BATCH_SIZE", 5)
    assert client.post(RETRY).json()["status"] == "idle"
    assert not calls
    assert client.post(BASE + "analyze").status_code == 503
    assert len(database.get_saved_analyses()) == 5
    assert client.get(QUEUE).json() == {
        "status": "Pending analysis",
        "pending_review_ids": list(range(6, 21)),
    }
    database.init_db()
    calls.clear()
    assert client.post(RETRY).status_code == 503
    assert sorted(i for batch in calls for i in batch) == list(range(6, 21))
    assert pending.pending_ids() == list(range(11, 21))
    assert len(database.get_saved_analyses()) == 10
    assert client.get(BASE + "tasks").json() == []

    fail_from = 100
    calls.clear()
    result = client.post(RETRY).json()
    assert sorted(i for batch in calls for i in batch) == list(range(11, 21))
    assert result["total_analyses"] == 20
    assert result["total_tasks"] == 1
    assert result["tasks"][0]["review_ids"] == list(range(1, 21))
    assert client.get(QUEUE).json()["pending_review_ids"] == []
    assert client.post(RETRY).json()["status"] == "idle"


def test_missing_key_and_snapshot_change(client, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY")
    assert client.post(BASE + "analyze").status_code == 503
    assert len(pending.pending_ids()) == 20
    changed = [Review.model_validate(r) for r in reviews()]
    changed[0].text = "Updated"
    with pytest.raises(pending.AnalysisConflict):
        pending.run_project_analysis(changed, retry_only=True)
    assert len(pending.pending_ids()) == 20
    with pending._run_lock:
        assert client.post(RETRY).status_code == 409


def test_retry_after_exhaustion_and_client_cleanup(client, monkeypatch):
    monkeypatch.setattr(ai, "MAX_WORKERS", 1)
    monkeypatch.setattr(ai.time, "sleep", Mock())
    factory = Mock()
    mock_client = factory.return_value
    mock_client.models.generate_content.side_effect = TimeoutError()
    monkeypatch.setattr(ai.genai, "Client", factory)
    assert client.post(BASE + "analyze").status_code == 503
    assert mock_client.models.generate_content.call_count == 8
    assert mock_client.close.call_count == 2
    assert factory.call_args.kwargs["http_options"].retry_options.attempts == 1
    assert factory.call_args.kwargs["http_options"].timeout == 20000
    assert len(pending.pending_ids()) == 20

    def respond(**kwargs):
        data = json.JSONDecoder().raw_decode(
            kwargs["contents"].split("Reviews:", 1)[1].lstrip()
        )[0]
        return Mock(
            text=json.dumps(
                [
                    dict(
                        review_id=r["review_id"],
                        category="Other",
                        sentiment="Neutral",
                        score=0,
                        root_cause="No issue reported",
                    )
                    for r in reversed(data)
                ]
            )
        )

    mock_client.models.generate_content.side_effect = respond
    response = client.post(BASE + "analyze").json()
    assert response["total_tasks"] == 0
    assert [a["review_id"] for a in response["analyses"]] == list(range(1, 21))
    assert not pending.pending_ids()
    assert mock_client.close.call_count == 4


def test_recovery_preserves_board_and_detects_missing_success(
    client, monkeypatch
):
    from backend.test_api import mock_analyze_reviews

    def analyze(_, number, items):
        return mock_analyze_reviews(items)

    monkeypatch.setattr(ai, "process_batch", analyze)
    initial = client.post(BASE + "analyze").json()["tasks"]
    task_id = initial[0]["id"]
    client.patch(BASE + f"tasks/{task_id}/status", json={"status": "Resolved"})
    previous = client.get(BASE + "tasks").json()
    assert previous[0]["status"] == "Resolved"

    def fail_second(key, number, items):
        if number == 2:
            raise TimeoutError()
        return analyze(key, number, items)

    monkeypatch.setattr(ai, "process_batch", fail_second)
    assert client.post(BASE + "analyze").status_code == 503
    assert client.get(BASE + "tasks").json() == previous
    assert pending.pending_ids() == list(range(11, 21))
    stored = database.get_saved_analyses()
    with database.connection() as db:
        db.execute("DELETE FROM review_analyses WHERE review_id = 1")
    assert client.post(RETRY).status_code == 409
    database.save_analyses(stored)
    monkeypatch.setattr(ai, "process_batch", analyze)
    assert client.post(RETRY).status_code == 200
    assert client.get(BASE + "tasks").json() == previous


def test_openapi_and_pending_view_do_not_require_inference(client):
    assert client.get("/docs").status_code == 200
    paths = client.get("/openapi.json").json()["paths"]
    assert "post" in paths[RETRY]
    assert "get" in paths[QUEUE]
    assert len(paths) == 8
    assert client.get(QUEUE).json() == {
        "status": "idle",
        "pending_review_ids": [],
    }
