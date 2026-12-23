"""Additional checks on the native 20-review seed. Original Z01-Z03 remain unchanged."""

import pytest
from fastapi.testclient import TestClient

from backend import database
from backend.main import app
from backend.models import Cluster, Review, Task
from backend.schemas import Review as ReviewInput
from backend.services.pipeline import build_results
from backend.test_api import mock_analyze_reviews
from backend.tests.fixtures_d4 import owner_headers

P = "/api/projects/1"


@pytest.fixture
def api(tmp_path, monkeypatch):
    for key in ("DATABASE_URL", "GOOGLE_API_KEY", "GEMINI_API_KEY"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setattr(database, "DB", tmp_path / "isolated.db")
    with TestClient(app, headers=owner_headers()) as client:
        yield client


def offline_card(api):
    res = api.get(P + "/reviews")
    assert res.status_code == 200
    rows = res.json()
    assert [r["id"] for r in rows] == list(range(1, 21))
    reviews = [ReviewInput.model_validate(r) for r in rows]
    cards = build_results(reviews, mock_analyze_reviews(reviews))["tasks"]
    assert len(cards) == 1
    assert cards[0].review_ids == [1, 2, 3]
    return cards[0], rows


def test_z04_native_generated_links(api):
    card, rows = offline_card(api)
    created = api.post(P + "/tasks", json=card.model_dump())
    assert created.status_code == 201
    reread = api.get(P + "/tasks")
    assert reread.status_code == 200
    saved = next(t for t in reread.json() if t["id"] == created.json()["id"])
    print(
        "sources",
        card.review_ids,
        "saved",
        saved["review_ids"],
        "cluster",
        saved["cluster_id"],
    )
    assert saved["review_ids"] == card.review_ids
    assert saved["cluster_id"] is not None


def test_z05_linked_cluster_control(api):
    card, rows = offline_card(api)
    with database.get_session_local()() as db:
        cluster = Cluster(project_id=1, title=card.title)
        db.add(cluster)
        db.flush()
        for rid in card.review_ids:
            db.get(Review, rid).cluster_id = cluster.id
        db.add(
            Task(
                id=1,
                project_id=1,
                cluster_id=cluster.id,
                title=card.title,
                category=card.category,
                priority=card.priority,
            )
        )
        db.commit()
    patch = api.patch(P + "/tasks/1/status", json={"status": "Resolved"})
    assert patch.status_code == 200
    assert patch.json()["review_ids"] == [1, 2, 3]
    tasks = api.get(P + "/tasks").json()
    assert len(tasks) == 1 and tasks[0]["status"] == "Resolved"
    ids = tasks[0]["review_ids"]
    assert ids == [1, 2, 3]
    texts = {r["id"]: r["text"] for r in api.get(P + "/reviews").json()}
    assert [texts[rid] for rid in ids] == [r["text"] for r in rows[:3]]
    print("explicit cluster after PATCH and GET", ids, "three exact texts")


@pytest.mark.parametrize(
    "method,path,body",
    [
        ("GET", "/api/projects", None),
        ("POST", "/api/projects", {"name": "Offline", "app_id": "4254"}),
        ("POST", P + "/tasks", {"title": "Offline"}),
    ],
)
def test_s02_new_routes_require_jwt(api, method, path, body):
    before = (api.get("/api/projects").json(), api.get(P + "/tasks").json())
    del api.headers["authorization"]
    result = api.request(method, path, json=body)
    api.headers.update(owner_headers())
    after = (api.get("/api/projects").json(), api.get(P + "/tasks").json())
    print(method, path, result.status_code, "unchanged", before == after)
    assert result.status_code == 401
    assert before == after
