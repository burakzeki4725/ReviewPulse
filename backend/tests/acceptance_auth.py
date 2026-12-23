"""Explicit D2 NFR-7 release checks. Run separately from demo regression."""

import pytest
from fastapi.testclient import TestClient

from backend import database
from backend.main import app
from backend.schemas import Task

P = "/api/projects/1"


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "/health"),
        ("GET", P + "/reviews"),
        ("GET", P + "/tasks"),
        ("GET", P + "/analyses"),
        ("GET", P + "/analyses/pending"),
        ("PATCH", P + "/tasks/1/status"),
        ("POST", P + "/analyze"),
        ("POST", P + "/analyses/retry"),
    ],
)
def test_missing_jwt_is_rejected(method, path, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with TestClient(app) as client:
        before = database.save_generated_tasks(
            [Task(id=1, title="Fixture", category="Other", priority="Low")]
        )
        kwargs = {"json": {"status": "Resolved"}} if method == "PATCH" else {}
        response = client.request(method, path, **kwargs)
        assert response.status_code == 401
        assert database.get_tasks() == before
        assert not database.get_pending_rows()
