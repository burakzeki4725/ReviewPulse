"""S01 on a relational seed. Each operation uses a new disposable database."""

import sqlite3

import pytest
from fastapi.testclient import TestClient

from backend import database
from backend.main import app
from backend.models import Task

P = "/api/projects/1"


def snapshot():
    with sqlite3.connect(database.DB) as conn:
        return tuple(conn.iterdump())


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
def test_missing_jwt_is_rejected(method, path, tmp_path, monkeypatch):
    for key in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "DATABASE_URL"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setattr(database, "DB", tmp_path / "jwt.db")
    with TestClient(app) as client:
        with database.get_session_local()() as db:
            db.add(
                Task(
                    id=1,
                    project_id=1,
                    title="Fixture",
                    category="Other",
                    status="To Do",
                    priority="Low",
                )
            )
            db.commit()
        before = snapshot()
        kwargs = {"json": {"status": "Resolved"}} if method == "PATCH" else {}
        response = client.request(method, path, **kwargs)
        after = snapshot()
        with database.get_session_local()() as db:
            status = db.get(Task, 1).status
        print(
            method,
            path,
            response.status_code,
            "unchanged",
            before == after,
            "task",
            status,
        )
        assert response.status_code == 401
        assert before == after
        assert status == "To Do"
