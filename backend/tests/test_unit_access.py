"""No network, database session or browser. Check policy, schema and relationship logic."""

from unittest.mock import Mock

import jwt
import pytest
from fastapi import HTTPException, Response
from fastapi.security import HTTPAuthorizationCredentials
from pydantic import ValidationError

from backend import auth, database
from backend.models import Cluster, ClusterSource, ProjectMember, Review, Task, User
from backend.schemas import LoginRequest, TaskCreate, UserCreate
from backend.services import pending


def test_session_duration_and_identity():
    # Arrange
    user = User(id=7, active=True)
    db = Mock()
    db.get.return_value = user
    # Act
    token = auth.issue_token(user.id)
    claims = jwt.decode(token, auth._KEY, algorithms=["HS256"], audience=auth.AUDIENCE)
    credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)
    # Assert
    assert claims["exp"] - claims["iat"] == 86400
    assert auth.current_user(credentials, db) is user
    db.get.assert_called_once_with(User, 7)
    user.active = False
    with pytest.raises(HTTPException) as error:
        auth.current_user(credentials, db)
    assert error.value.status_code == 401


@pytest.mark.parametrize("uid,seconds", [("0", 60), ("7", 86401), ("x", 60)])
def test_signed_but_invalid_claims(uid, seconds):
    now = int(auth.time.time())
    token = jwt.encode(
        dict(
            sub=uid,
            exp=now + seconds,
            iat=now,
            iss=auth.ISSUER,
            aud=auth.AUDIENCE,
            jti="test",
        ),
        auth._KEY,
        algorithm="HS256",
    )
    with pytest.raises(HTTPException) as error:
        auth.token_subject(token)
    assert error.value.status_code == 401


def test_membership_never_implied_by_admin_flag():
    user = User(id=8, is_admin=True)
    db = Mock()
    db.get.side_effect = [None, object()]
    with pytest.raises(HTTPException) as error:
        auth.membership(5, user, db)
    assert error.value.status_code == 403
    db.get.assert_any_call(ProjectMember, (8, 5))
    membership = ProjectMember(project_id=5, user_id=8, role="Developer")
    db.get.side_effect = [membership]
    assert auth.membership(5, user, db) is membership
    with pytest.raises(HTTPException) as error:
        auth.owner(membership)
    assert error.value.status_code == 403
    membership.role = "Owner"
    assert auth.owner(membership) is membership


def test_login_unknown_or_missing_credentials():
    db = Mock()
    db.query.return_value.filter_by.return_value.first.return_value = None
    with pytest.raises(HTTPException) as error:
        auth.login(
            LoginRequest(email="missing@example.org", password=""), Response(), db
        )
    assert error.value.status_code == 401
    db.commit.assert_not_called()
    with pytest.raises(HTTPException) as error:
        auth.current_user(None, db)
    assert error.value.status_code == 401


@pytest.mark.parametrize("value", ["allletters", "123456789", "ş8" * 32])
def test_password_limits(value):
    with pytest.raises(ValidationError):
        UserCreate(email="person@example.org", password=value)


def test_redact_account_repr():
    value = "Testing1"
    account = UserCreate(email="  PERSON@example.org ", password=value)
    assert account.email == "person@example.org" and value not in repr(account)
    with pytest.raises(ValidationError):
        UserCreate(email="not-mail", password=value)
    with pytest.raises(ValidationError):
        LoginRequest(email=account.email, password="ş8" * 32)


@pytest.mark.parametrize("ids", [[True], [0], [1.0], [1, 1], [None], ["2"]])
def test_source_ids_are_strict(ids):
    with pytest.raises(ValidationError):
        TaskCreate(title="Source", review_ids=ids)
    assert TaskCreate(title="Source", review_ids=[2, 1]).review_ids == [2, 1]


def test_relational_evidence_preserves_order_and_scope():
    cluster = Cluster(
        project_id=7, reviews=[Review(id=4, project_id=7), Review(id=8, project_id=9)]
    )
    task = Task(project_id=7)
    assert task.review_ids == []
    task.cluster = cluster
    assert task.review_ids == [4]
    cluster.sources = [
        ClusterSource(review_id=i, position=j) for j, i in enumerate((4, 1))
    ]
    assert task.review_ids == [4, 1]
    task.project_id = 9
    assert task.review_ids == []


def test_resolved_and_invalid_dates_are_not_overdue():
    task = Task(status="In Progress", due_date="2000-01-01")
    assert task.is_overdue
    task.status = "Resolved"
    assert not task.is_overdue
    task.status = "To Do"
    task.due_date = "invalid"
    assert not task.is_overdue


def test_partial_analysis_is_project_scoped(monkeypatch):
    store = Mock()
    store.get_pending_rows.return_value = []
    monkeypatch.setattr(pending, "database", store)
    monkeypatch.setattr(
        pending, "run_pipeline", Mock(side_effect=pending.IncompleteAnalysis([], [21]))
    )
    with pytest.raises(pending.IncompleteAnalysis):
        pending.run_project_analysis([], project_id=7)
    store.record_incomplete.assert_called_once_with([], [21], pending._snapshot([]), 7)
    store.publish_analysis.assert_not_called()


def test_reject_other_projects_sources_before_insert():
    session = Mock()
    session.scalars.return_value.all.return_value = []
    from backend.schemas import Task as Payload

    task = Payload(
        id=0, title="Fixture", category="UX/UI", priority="Low", review_ids=[1, 2, 3]
    )
    with pytest.raises(database.ClusterConflict, match="out-of-project"):
        database._upsert_tasks(session, 9, [task])
    session.flush.assert_not_called()
