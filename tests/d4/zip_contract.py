"""Exercise the integrated app with the original three-review ZIP fixture."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend import database
from backend.main import app
from backend.tests.fixtures_d4 import owner_headers

TEAM = Path(__file__).resolve().parents[2]
P = "/api/projects"


@pytest.fixture
def api(tmp_path, monkeypatch):
    assert Path(database.__file__).resolve() == Path.cwd() / "backend/database.py"
    from backend import seed
    from backend.services import import_reviews

    assert Path.cwd() == TEAM and hasattr(database, "get_session_local")
    fixture = Path(os.environ.get("D4_ZIP_DATA", TEAM / "tests/d4/fixtures")).resolve()
    assert len(json.loads((fixture / "sample_reviews.json").read_text())) == 3
    assert len(json.loads((fixture / "sample_tasks.json").read_text())) == 1
    monkeypatch.setattr(seed, "DATA_DIR", fixture)
    monkeypatch.setattr(
        import_reviews,
        "_store_json",
        lambda *args, **kwargs: {"results": [{"trackId": 8401}]},
    )
    monkeypatch.setenv("REVIEWPULSE_SCHEDULER", "0")
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setattr(database, "DB", tmp_path / "isolated.db")
    with TestClient(app, headers=owner_headers()) as client:
        yield client


def test_z01_project_isolation(api):
    assert api.get("/health").status_code == 200
    assert api.post(P, json={"name": ""}).status_code == 422
    new = api.post(P, json={"name": "Fixture", "app_id": "8401"})
    assert new.status_code == 201
    assert new.json() in api.get(P).json()
    assert api.get(P + f"/{new.json()['id']}/reviews").json() == []
    assert api.get(P + "/999/reviews").status_code == 404
    assert len(api.get(P + "/1/reviews").json()) == 3


def test_z02_task_lifecycle(api):
    tasks = P + "/1/tasks"
    assert api.post(tasks, json={}).status_code == 422
    card = api.post(tasks, json={"title": "Investigate"})
    assert card.status_code == 201
    route = tasks + f"/{card.json()['id']}/status"
    assert api.patch(route, json={"status": "Done"}).status_code == 422
    assert api.patch(route, json={"status": "Resolved"}).status_code == 200
    assert dict(card.json(), status="Resolved") in api.get(tasks).json()
    assert api.get(P + "/999/tasks").status_code == 404


def test_z03_generated_task_roundtrip(api, tmp_path):
    # Exchange synthetic JSON across processes. The two apps both use the name backend.
    rows = api.get(P + "/1/reviews").json()
    code = """
import json, sys
from backend.services.pipeline import build_results
from backend.schemas import Review
from backend.test_api import mock_analyze_reviews
reviews = [Review.model_validate(row) for row in json.load(sys.stdin)]
cards = build_results(reviews, mock_analyze_reviews(reviews))["tasks"]
assert len(cards) == 1
print(cards[0].model_dump_json())
"""
    env = dict(
        os.environ,
        PYTHONPATH="",
        GEMINI_API_KEY="",
        GOOGLE_API_KEY="",
        REVIEWPULSE_DB=str(tmp_path / "team.db"),
        PYTHON_DOTENV_DISABLED="1",
    )
    result = subprocess.run(
        [sys.executable, "-c", code],
        cwd=TEAM,
        env=env,
        input=json.dumps(rows),
        capture_output=True,
        check=True,
        text=True,
        timeout=30,
    )
    card = json.loads(result.stdout)
    assert card["review_ids"] == [r["id"] for r in rows] == [1, 2, 3]
    # The integrated handler must preserve source IDs on a generated card.
    created = api.post(P + "/1/tasks", json=card)
    assert created.status_code == 201
    saved = next(
        t for t in api.get(P + "/1/tasks").json() if t["id"] == created.json()["id"]
    )
    assert saved["review_ids"] == card["review_ids"]
    assert saved["cluster_id"] is not None
    assert saved["title"] == card["title"]
    assert created.json()["review_ids"] == saved["review_ids"]
