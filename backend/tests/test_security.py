"""Offline integration tests using the actual registration, login and permission checks."""

import secrets
import time
from unittest.mock import Mock

import bcrypt
import jwt
import pytest
from fastapi.testclient import TestClient

from backend import auth, database
from backend.main import app
from backend.models import Review, User
from backend.services import review_analyzer as ai
from backend.test_api import mock_analyze_reviews
from backend.tests.fixtures_d4 import owner_headers

P = "/api/projects"
LOGIN = "/api/auth/login"
REGISTER = "/api/auth/register"


@pytest.fixture
def client(monkeypatch):
    # Project IDs 221 and 222 represent known storefront apps in this test.
    from backend.services import import_reviews

    monkeypatch.setattr(
        import_reviews,
        "_store_json",
        lambda client, path, **kwargs: {
            "results": [{"trackId": int(kwargs["params"]["id"])}]
        },
    )
    with TestClient(app) as http:
        yield http


def new_user(client, email):
    info = {"email": email, "password": secrets.token_hex(14) + "Aa2"}
    created = client.post(REGISTER, json=info)
    assert created.status_code == 201
    return info, {"Authorization": "Bearer " + created.json()["access_token"]}


def test_register_login_and_deactivate(client):
    info, header = new_user(client, "Alice@example.org")
    assert client.get(P, headers=header).json() == []
    assert client.post(REGISTER, json=info).status_code == 409
    result = client.post(LOGIN, json=info)
    assert result.status_code == 200 and result.headers["cache-control"] == "no-store"
    token = result.json()["access_token"]
    with database.get_session_local().begin() as db:
        account = db.get(User, auth.token_subject(token))
        assert account.email == "alice@example.org" and not account.is_admin
        assert bcrypt.checkpw(info["password"].encode(), account.password_hash.encode())
        account.active = False
    assert client.get(P, headers=header).status_code == 401
    assert client.post(LOGIN, json=info).status_code == 401


def test_bad_password_is_not_echoed(client):
    for value in ("lettersOnly", "123456789", "Abc2", "ş9" * 30):
        result = client.post(
            REGISTER, json={"email": "a@example.org", "password": value}
        )
        assert result.status_code == 422 and value not in result.text


def test_login_lockout_and_recovery(client, monkeypatch):
    info, _ = new_user(client, "lock@example.org")
    # Control the lockout clock independently from the JWT library.
    clock = Mock()
    clock.time.return_value = int(time.time())
    monkeypatch.setattr(auth, "time", clock)
    for _ in range(5):
        assert (
            client.post(LOGIN, json=dict(info, password="invalid")).status_code == 401
        )
    assert client.post(LOGIN, json=info).status_code == 429
    clock.time.return_value += 901
    assert client.post(LOGIN, json=info).status_code == 200


@pytest.mark.parametrize(
    "kind", ["expired", "tampered", "invalid", "wrong-audience", "no-expiry", "future"]
)
def test_invalid_token_on_all_protected_operations(client, kind):
    now = int(time.time())
    claims = dict(
        sub="1",
        iat=now,
        exp=now + 60,
        jti="fixture",
        iss=auth.ISSUER,
        aud=auth.AUDIENCE,
    )
    if kind == "expired":
        claims.update(iat=now - 120, exp=now - 1)
    if kind == "future":
        claims.update(iat=now + 60, exp=now + 120)
    if kind == "no-expiry":
        del claims["exp"]
    if kind == "wrong-audience":
        claims["aud"] = "elsewhere"
    key = secrets.token_bytes(48) if kind == "tampered" else auth._KEY
    token = (
        "malformed" if kind == "invalid" else jwt.encode(claims, key, algorithm="HS256")
    )
    paths = app.openapi()["paths"]
    for path, ops in paths.items():
        if path in (LOGIN, REGISTER):
            continue
        for method in ops:
            url = path.format(
                project_id=1, task_id=1, user_id=1, job_id="missing", review_id=1
            )
            response = client.request(
                method, url, headers={"Authorization": "Bearer " + token}
            )
            assert response.status_code == 401
            assert response.headers["www-authenticate"] == "Bearer"
    assert database.get_tasks() == [] and not database.get_pending_rows()


def test_membership_roles_and_project_isolation(client):
    _, alice = new_user(client, "alice@example.org")
    bob_info, bob = new_user(client, "bob@example.org")
    project = client.post(P, headers=alice, json={"name": "Private", "app_id": "221"})
    assert project.status_code == 201
    path = P + "/" + str(project.json()["id"])
    assert client.get(P, headers=alice).json() == [project.json()]
    assert client.get(P, headers=bob).json() == []
    for op in ("reviews", "tasks", "analyses", "analyses/pending"):
        assert client.get(path + "/" + op, headers=bob).status_code == 403
    for op in ("analyze", "analyses/retry"):
        assert client.post(path + "/" + op, headers=bob).status_code == 403
    assert (
        client.post(path + "/tasks", headers=bob, json={"title": "Other"}).status_code
        == 403
    )
    invite = dict(email=bob_info["email"], role="Developer")
    assert client.post(path + "/members", headers=alice, json=invite).status_code == 201
    assert client.post(path + "/members", headers=bob, json=invite).status_code == 403
    assert client.post(path + "/members", headers=alice, json=invite).status_code == 409
    assert client.get(P, headers=bob).json() == [project.json()]
    assert client.post(path + "/analyze", headers=bob).status_code == 403
    assert client.get(P + "/1/reviews", headers=bob).status_code == 403
    assert (
        client.post(
            path + "/tasks", headers=alice, json={"title": "Bad", "assignee_id": 1}
        ).status_code
        == 422
    )
    task = client.post(path + "/tasks", headers=alice, json={"title": "Private"}).json()
    status = f"/tasks/{task['id']}/status"
    assert (
        client.patch(
            P + "/1" + status, json={"status": "Resolved"}, headers=owner_headers()
        ).status_code
        == 404
    )
    assert (
        client.patch(
            path + status, json={"status": "Resolved"}, headers=owner_headers()
        ).status_code
        == 403
    )
    assert client.get(path + "/tasks", headers=bob).json() == [task]
    assert (
        client.patch(
            path + status, json={"status": "Resolved"}, headers=bob
        ).status_code
        == 200
    )
    assert client.get(path + "/tasks", headers=alice).json() == [
        dict(task, status="Resolved")
    ]


def test_isolated_analysis_and_retry(client, monkeypatch):
    _, other = new_user(client, "other@example.org")
    pid = client.post(
        P, headers=other, json={"name": "Second", "app_id": "222"}
    ).json()["id"]
    path = P + f"/{pid}"
    with database.get_session_local().begin() as db:
        for i in (21, 22, 23):
            db.add(
                Review(
                    id=i,
                    project_id=pid,
                    rating=2,
                    date="2026-12-16",
                    text="Offline",
                    external_id=str(i),
                )
            )
    for ids, code in [([21, 21, 22], 422), ([1, 2, 3], 409), ([21, 22, 1], 409)]:
        assert (
            client.post(
                path + "/tasks", json=dict(title="Bad", review_ids=ids), headers=other
            ).status_code
            == code
        )
    assert client.get(path + "/tasks", headers=other).json() == []
    with monkeypatch.context() as ctx:
        ctx.delenv("GEMINI_API_KEY")
        for root, h in ((P + "/1", owner_headers()), (path, other)):
            assert client.post(root + "/analyze", headers=h).status_code == 503
    assert database.get_pending_rows(pid)[0]["review_id"] == 21
    monkeypatch.setattr(
        ai, "process_batch", lambda k, n, items: mock_analyze_reviews(items)
    )
    result = client.post(path + "/analyses/retry", headers=other)
    assert result.status_code == 200
    assert result.json()["tasks"][0]["review_ids"] == [21, 22, 23]
    assert result.json()["tasks"][0]["project_id"] == pid
    assert not database.get_pending_rows(pid)
    assert len(database.get_pending_rows(1)) == 20
    assert database.get_saved_analyses(1) == database.get_tasks(1) == []
    assert [a.review_id for a in database.get_saved_analyses(pid)] == [21, 22, 23]
