"""D2 end-to-end backend flows with the real database and offline providers."""

import json
import os
import subprocess
import sys
from datetime import date

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from sqlalchemy import select

from backend import database, lifecycle, settings
from backend.auth import issue_token
from backend.locks import project_lock
from backend.main import app
from backend.models import (
    AnalysisJob,
    AnalysisVersion,
    AppSetting,
    Project,
    ProjectMember,
    Review,
    ReviewMask,
    Task,
    User,
)
from backend.schemas import Analysis
from backend.services import backup, import_reviews, jobs, pending
from backend.services.review_analyzer import IncompleteAnalysis


@pytest.fixture
def postgres_database(monkeypatch):
    """Opt in to the same integration suite on a fresh PostgreSQL database per case."""
    dsn = os.getenv("REVIEWPULSE_TEST_POSTGRES_URL")
    if not dsn:
        yield
        return
    from uuid import uuid4

    import psycopg
    from psycopg import sql
    from sqlalchemy.engine import make_url

    name = "reviewpulse_test_" + uuid4().hex
    with psycopg.connect(dsn, autocommit=True) as connection:
        connection.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
        monkeypatch.setenv(
            "DATABASE_URL",
            make_url(dsn).set(database=name).render_as_string(hide_password=False),
        )
        monkeypatch.setenv(
            "REVIEWPULSE_JWT_SECRET", "only-for-isolated-postgres-test-environment"
        )
        try:
            yield
        finally:
            database.get_engine().dispose()
            connection.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(name)))


@pytest.fixture
def backend(monkeypatch, postgres_database):
    monkeypatch.setenv("REVIEWPULSE_SEED_DEMO", "0")
    with TestClient(app) as client:
        with database.get_session_local().begin() as db:
            users = [
                User(
                    email=f"{role}@test.invalid",
                    password_hash="!",
                    is_admin=role == "admin",
                )
                for role in ("owner", "developer", "other", "admin")
            ]
            projects = [
                Project(name=name, app_id="24680", auto_import=False)
                for name in ("First", "Second")
            ]
            db.add_all(users + projects)
            db.flush()
            for user, project, role in (
                (users[0], projects[0], "Owner"),
                (users[1], projects[0], "Developer"),
                (users[0], projects[1], "Owner"),
                (users[2], projects[1], "Developer"),
            ):
                db.add(ProjectMember(user_id=user.id, project_id=project.id, role=role))
        headers = {
            user.email.split("@")[0]: {
                "Authorization": "Bearer " + issue_token(user.id)
            }
            for user in users
        }
        yield (
            client,
            f"/api/projects/{projects[0].id}",
            f"/api/projects/{projects[1].id}",
            headers,
        )


def record(
    index, *, text="Alice Reviewer reports settings crash on launch", rating=1, **extra
):
    return {
        "id": str(index),
        "rating": rating,
        "title": "Settings crash",
        "text": text,
        "date": "2026-12-16",
        "app_version": "1.2",
        "country": "US",
        "userName": "Alice Reviewer",
        **extra,
    }


def upload(client, project, headers, rows):
    response = client.post(
        project + "/reviews/upload",
        headers=headers,
        files={"file": ("reviews.json", json.dumps(rows))},
    )
    assert response.status_code == 202, response.text
    return response.json()


def crash(review):
    return Analysis(
        review_id=review.id,
        category="Crash/Bug",
        sentiment="Negative",
        score=-0.8,
        root_cause="Settings crashes on launch",
    )


def test_upload_mask_partial_failure_hourly_recovery_and_correction(
    backend, monkeypatch
):
    client, first, second, headers = backend
    owner, developer = headers["owner"], headers["developer"]
    sent = []

    def provider(reviews):
        assert all(
            "Alice Reviewer" not in review.text and "[NICKNAME]" in review.text
            for review in reviews
        )
        sent.append([review.id for review in reviews])
        outcomes = [crash(review) for review in reviews]
        if len(sent) == 1:
            raise IncompleteAnalysis(outcomes[:2], [reviews[-1].id])
        return outcomes

    monkeypatch.setattr(pending, "analyze_reviews", provider)
    posted = upload(
        client, first, owner, [record(1), record(2), record(3), {"rating": 1}]
    )
    assert (posted["imported"], posted["updated"], posted["skipped"]) == (3, 0, 1)
    job = first + "/jobs/" + posted["job_id"]
    assert client.get(job, headers=developer).json()["status"] == "queued"
    assert (
        client.get(second + "/jobs/" + posted["job_id"], headers=owner).status_code
        == 404
    )
    assert client.get(job, headers=headers["other"]).status_code == 403
    jobs.drain_jobs()
    assert client.get(job, headers=owner).json()["status"] == "pending"
    assert client.get(first + "/analyses/pending", headers=owner).json()[
        "pending_review_ids"
    ] == [sent[0][-1]]
    assert len(client.get(first + "/analyses", headers=owner).json()) == 2
    assert client.get(first + "/tasks", headers=owner).json() == []
    feed_calls = []
    monkeypatch.setattr(
        import_reviews, "fetch_store_reviews", lambda app_id: feed_calls.append(app_id)
    )
    jobs.schedule_hourly()
    jobs.schedule_hourly()
    jobs.drain_jobs()
    assert not feed_calls and sent[1] == [sent[0][-1]]
    assert (
        client.get(first + "/analyses/pending", headers=developer).json()["status"]
        == "idle"
    )
    assert client.get(second + "/analyses", headers=owner).json() == []
    saved = client.get(first + "/reviews", headers=owner).json()
    assert all(
        "Alice Reviewer" in row["text"] and "reviewer_nickname" not in row
        for row in saved
    )
    assert len(client.get(first + "/tasks", headers=developer).json()) == 1

    category_path = f"/reviews/{saved[0]['id']}/analysis/category"
    assert (
        client.patch(
            first + category_path, headers=developer, json={"category": "UX/UI"}
        ).status_code
        == 403
    )
    assert (
        client.patch(
            second + category_path, headers=owner, json={"category": "UX/UI"}
        ).status_code
        == 404
    )
    edited = client.patch(
        first + category_path, headers=owner, json={"category": "UX/UI"}
    )
    assert edited.status_code == 200 and edited.json()["user_edited"]
    duplicate = upload(client, first, owner, [record(i) for i in (1, 2, 3)])
    assert duplicate["skipped"] == 3
    jobs.drain_jobs()
    assert len(sent) == 2
    changed = upload(client, first, owner, [record(1, rating=2)])
    assert changed["updated"] == 1
    assert len(client.get(first + "/analyses", headers=owner).json()) == 2
    jobs.drain_jobs()
    assert sent[2] == [saved[0]["id"]]
    assert (
        client.get(first + "/analyses", headers=owner).json()[0]["category"] == "UX/UI"
    )
    assert (
        client.get(
            first + "/reviews?rating=2&category=UX%2FUI&page=1", headers=owner
        ).json()[0]["id"]
        == saved[0]["id"]
    )
    summary = client.get(
        first + "/analytics?start_date=2026-12-16&end_date=2026-12-16",
        headers=developer,
    ).json()
    assert summary["processed_count"] == 3 and summary["negative_ratio"] == 1
    assert summary["category_counts"]["UX/UI"] == 1
    assert summary["weekly_sentiment"][0]["week_start"] == "2026-12-14"
    assert summary["weekly_sentiment"][0]["mean_score"] == pytest.approx(-0.8)


def test_upload_csv_limits_and_known_alias_missing_from_edit(backend, monkeypatch):
    client, first, _, headers = backend
    owner = headers["owner"]
    endpoint = first + "/reviews/upload"
    csv = (
        "id,rating,text,date,nickname\n"
        "abc,1,Alice Reviewer sees a crash,2026-12-10,Alice Reviewer\n"
        "def,2,,2026-12-10,\n"
    )
    assert (
        client.post(
            endpoint, headers=headers["developer"], files={"file": ("reviews.csv", csv)}
        ).status_code
        == 403
    )
    accepted = client.post(
        endpoint, headers=owner, files={"file": ("reviews.csv", csv)}
    )
    assert accepted.status_code == 202 and accepted.json()["skipped"] == 1
    updated = record("abc", text="Alice Reviewer sees a new crash")
    updated.pop("userName")
    assert upload(client, first, owner, [updated])["skipped"] == 1
    assert (
        client.get(first + "/reviews", headers=owner).json()[0]["text"]
        == "Alice Reviewer sees a crash"
    )
    assert (
        client.post(
            endpoint, headers=owner, files={"file": ("x.txt", "hello")}
        ).status_code
        == 422
    )
    assert (
        client.post(
            endpoint, headers=owner, files={"file": ("x.json", "{}")}
        ).status_code
        == 422
    )
    assert client.post(endpoint, headers=owner, json=[]).status_code == 415
    monkeypatch.setattr(import_reviews, "MAX_UPLOAD", 16)
    assert (
        client.post(endpoint, headers=owner, files={"file": ("x.csv", csv)}).status_code
        == 413
    )
    assert len(client.get(first + "/reviews", headers=owner).json()) == 1


def test_store_job_retry_after_worker_exit_and_feed_outage(backend, monkeypatch):
    client, first, _, headers = backend
    owner = headers["owner"]
    feed_calls = []

    def fetch(app_id):
        feed_calls.append(app_id)
        return [
            import_reviews.ImportedReview.model_validate(record(1, source="app_store"))
        ], 0

    monkeypatch.setattr(import_reviews, "fetch_store_reviews", fetch)
    monkeypatch.setattr(
        pending, "analyze_reviews", lambda rows: [crash(row) for row in rows]
    )
    response = client.post(first + "/reviews/import", headers=owner)
    assert response.status_code == 202
    job_id = response.json()["job_id"]
    with database.get_session_local().begin() as db:
        job = db.get(AnalysisJob, job_id)
        job.status, job.started_at = "running", jobs.timestamp()
    jobs.drain_jobs()
    result = client.get(first + "/jobs/" + job_id, headers=owner).json()
    assert (
        result["status"] == "success"
        and result["imported"] == 1
        and result["processed"] == 1
    )
    assert feed_calls == ["24680"]
    assert upload(client, first, owner, [record(1, source="app_store")])["skipped"] == 1
    jobs.drain_jobs()

    def outage(app_id):
        raise import_reviews.StoreUnavailable(
            "App Store could not be reached. Try again later."
        )

    monkeypatch.setattr(import_reviews, "fetch_store_reviews", outage)
    assert (
        client.patch(first, headers=owner, json={"auto_import": True}).status_code
        == 200
    )
    jobs.schedule_hourly()
    jobs.drain_jobs()
    latest = client.get(first + "/jobs", headers=owner).json()
    hourly = next(item for item in latest if item["kind"] == "hourly")
    assert hourly["status"] == "failed" and "App Store" in hourly["feed_error"]
    assert len(client.get(first + "/reviews", headers=owner).json()) == 1
    assert len(client.get(first + "/analyses", headers=owner).json()) == 1
    assert client.get(first + "/tasks", headers=owner).status_code == 200


def test_project_lifecycle_membership_and_cascade(backend, monkeypatch):
    client, first, second, headers = backend
    owner, developer = headers["owner"], headers["developer"]
    monkeypatch.setattr(
        import_reviews, "_store_json", lambda *args, **kwargs: {"results": []}
    )
    assert (
        client.post(
            "/api/projects", headers=owner, json={"name": "Unknown", "app_id": "86420"}
        ).status_code
        == 422
    )
    monkeypatch.setattr(
        import_reviews,
        "_store_json",
        lambda *args, **kwargs: {"results": [{"trackId": 86420}]},
    )
    assert (
        client.post(
            "/api/projects", headers=owner, json={"name": "Known", "app_id": "86420"}
        ).status_code
        == 201
    )
    assert (
        client.patch(first, headers=developer, json={"name": "Denied"}).status_code
        == 403
    )
    assert client.delete(first, headers=developer).status_code == 403
    assert (
        client.patch(first, headers=owner, json={"name": "Renamed"}).json()["name"]
        == "Renamed"
    )
    member = client.get(first + "/members", headers=developer).json()[0]
    assert member["email"] == "developer@test.invalid"
    assert client.delete(first + "/members/2", headers=developer).status_code == 403
    assert client.delete(first + "/members/2", headers=owner).status_code == 204
    assert client.get(first, headers=developer).status_code == 403
    upload(client, first, owner, [record(1), record(2), record(3)])
    upload(client, second, owner, [record(1)])
    monkeypatch.setattr(
        pending, "analyze_reviews", lambda rows: [crash(row) for row in rows]
    )
    jobs.drain_jobs()
    assert client.delete(first, headers=owner).status_code == 204
    lifecycle.initialize()
    assert client.get(first, headers=owner).status_code == 404
    assert len(client.get(second + "/reviews", headers=owner).json()) == 1
    with database.get_session_local()() as db:
        for entity in (Review, ReviewMask, AnalysisVersion, AnalysisJob):
            assert len(db.scalars(select(entity)).all()) == 1
        assert not db.scalars(select(Task)).all()


def test_task_edits_survive_ai_and_delete_keeps_evidence(backend, monkeypatch):
    client, first, _, headers = backend
    owner, developer = headers["owner"], headers["developer"]
    monkeypatch.setattr(
        pending, "analyze_reviews", lambda rows: [crash(row) for row in rows]
    )
    upload(client, first, owner, [record(i) for i in (1, 2, 3)])
    jobs.drain_jobs()
    entry = client.get(first + "/tasks", headers=owner).json()[0]
    path = first + "/tasks/" + str(entry["id"])
    assert len(client.get(path + "/reviews", headers=developer).json()) == 3
    changes = {
        "title": "=Manual title",
        "description": "Owner notes",
        "priority": "Low",
        "category": "Other",
        "assignee_id": 2,
        "due_date": "2020-01-01",
    }
    assert client.patch(path, headers=developer, json=changes).status_code == 403
    assert client.patch(path, headers=owner, json={"assignee_id": 3}).status_code == 422
    assert (
        client.patch(path, headers=owner, json={"due_date": "2030-02-30"}).status_code
        == 422
    )
    saved = client.patch(path, headers=owner, json=changes)
    assert saved.status_code == 200 and saved.json()["is_overdue"]
    assert (
        client.patch(
            path + "/status", headers=developer, json={"status": "In Progress"}
        ).status_code
        == 200
    )
    upload(client, first, owner, [record(4)])
    jobs.drain_jobs()
    updated = client.get(path, headers=owner).json()
    assert len(updated["review_ids"]) == 4 and updated["status"] == "In Progress"
    assert {key: updated[key] for key in changes} == changes
    csv = client.get(first + "/tasks/export.csv?priority=Low", headers=developer).text
    assert "'=Manual title,Other,Low,In Progress,4" in csv
    assert client.delete(path, headers=developer).status_code == 403
    assert client.delete(path, headers=owner).status_code == 204
    upload(client, first, owner, [record(1, rating=2)])
    jobs.drain_jobs()
    assert client.get(first + "/tasks", headers=owner).json() == []
    assert len(client.get(first + "/reviews", headers=owner).json()) == 4


def test_admin_can_rotate_key_and_deactivate(backend, monkeypatch):
    client, first, _, headers = backend
    administrator, owner, developer = (
        headers["admin"],
        headers["owner"],
        headers["developer"],
    )
    path = "/api/admin/gemini-key"
    key = "synthetic-provider-key"
    monkeypatch.setenv("REVIEWPULSE_SETTINGS_KEY", Fernet.generate_key().decode())
    assert client.put(path, headers=owner, json={"key": key}).status_code == 403
    assert client.put(path, headers=administrator, json={"key": key}).status_code == 204
    assert key not in client.get(path, headers=administrator).text
    assert key not in client.get("/api/admin/users", headers=administrator).text
    assert settings.gemini_key() == key
    with database.get_session_local()() as db:
        assert key not in db.get(AppSetting, "gemini_key").value
    assert client.get(first, headers=administrator).status_code == 403
    assert (
        client.patch(
            "/api/admin/users/2", headers=owner, json={"active": False}
        ).status_code
        == 403
    )
    assert (
        client.patch(
            "/api/admin/users/2", headers=administrator, json={"active": False}
        ).status_code
        == 200
    )
    assert client.get("/api/auth/me", headers=developer).status_code == 401
    assert client.get(first + "/tasks", headers=developer).status_code == 401


def test_shared_process_lock_and_daily_sqlite_backup(backend, tmp_path):
    client, first, second, headers = backend
    env = {**os.environ, "REVIEWPULSE_DB": str(database.DB)}
    program = (
        "from backend.locks import ProjectBusy, project_lock\n"
        "try:\n    with project_lock(1): pass\n"
        'except ProjectBusy:\n    with project_lock(2): print("busy and isolated")\n'
    )
    with project_lock(1):
        result = subprocess.run(
            [sys.executable, "-c", program],
            env=env,
            check=True,
            capture_output=True,
            text=True,
            timeout=30,
        )
        assert result.stdout.strip() == "busy and isolated"
        assert (
            client.post(first + "/analysis", headers=headers["owner"]).status_code
            == 409
        )
        assert (
            client.post(second + "/analysis", headers=headers["owner"]).status_code
            == 202
        )
    if database.get_engine().dialect.name == "postgresql":
        return
    directory = tmp_path / "backup-target"
    backup.create_backup(directory)
    (snapshot,) = directory.iterdir()
    assert date.today().isoformat() in snapshot.name
    backup.create_backup(directory)
    restored = tmp_path / "restore-check.sqlite3"
    backup.restore(snapshot, restored)
    import sqlite3

    with sqlite3.connect(restored) as connection:
        assert connection.execute("SELECT count(*) FROM projects").fetchone() == (2,)
    with pytest.raises(FileExistsError):
        backup.restore(snapshot, restored)


def test_scheduler_persists_and_runs_job_without_blocking_api(backend, monkeypatch):
    from threading import Event
    from time import monotonic, sleep

    client, first, _, headers = backend
    owner = headers["owner"]
    started, release = Event(), Event()

    def provider(rows):
        started.set()
        assert release.wait(10)
        return [crash(row) for row in rows]

    monkeypatch.setattr(pending, "analyze_reviews", provider)
    monkeypatch.setattr(backup, "daily_backup", lambda: None)
    job_id = upload(client, first, owner, [record(1)])["job_id"]
    monkeypatch.setenv("REVIEWPULSE_SCHEDULER", "1")
    scheduler = jobs.start_scheduler()
    try:
        assert started.wait(10)
        path = first + "/jobs/" + job_id
        assert client.get(path, headers=owner).json()["status"] == "running"
        assert client.get(first + "/reviews", headers=owner).status_code == 200
        assert client.post(first + "/analyze", headers=owner).status_code == 409
        release.set()
        deadline = monotonic() + 5
        while (
            client.get(path, headers=owner).json()["status"] == "running"
            and monotonic() < deadline
        ):
            sleep(0.05)
        assert client.get(path, headers=owner).json()["status"] == "success"
    finally:
        release.set()
        scheduler.shutdown()


def test_additive_upgrade_preserves_existing_relational_database_and_never_reseeds(
    monkeypatch, postgres_database
):
    from sqlalchemy import inspect

    engine = database.get_engine()
    previous = {
        "users",
        "projects",
        "project_members",
        "reviews",
        "tasks",
        "clusters",
        "analysis_results",
        "pending_analysis",
        "cluster_sources",
        "login_guard",
        "analysis_versions",
        "review_masks",
        "ai_generated_tasks",
    }
    database.Base.metadata.create_all(
        engine,
        tables=[
            table
            for table in database.Base.metadata.sorted_tables
            if table.name in previous
        ],
    )
    with database.get_session_local().begin() as db:
        db.add(Project(id=1, name="Existing", app_id="123456789", auto_import=False))
    monkeypatch.setenv("REVIEWPULSE_SEED_DEMO", "1")
    lifecycle.initialize()
    assert {
        "analysis_jobs",
        "task_customizations",
        "dismissed_ai_tasks",
        "app_settings",
    }.issubset(inspect(engine).get_table_names())
    with database.get_session_local().begin() as db:
        existing = db.get(Project, 1)
        assert existing.name == "Existing" and not existing.auto_import
        assert not db.scalars(select(User)).all()
        db.delete(existing)
    lifecycle.initialize()
    with database.get_session_local()() as db:
        assert db.get(Project, 1) is None


def test_queued_full_analysis_and_task_notes(backend, monkeypatch):
    client, first, second, headers = backend
    owner, developer = headers["owner"], headers["developer"]
    upload(client, first, owner, [record(1)])

    def analyze(reviews, **kwargs):
        assert kwargs["check_snapshot"]
        assert len(reviews) == 1 and "[NICKNAME]" in reviews[0].text
        return {"total_analyses": 1}

    monkeypatch.setattr(pending, "run_project_analysis", analyze)
    assert (
        client.post(first + "/analysis?mode=full", headers=developer).status_code == 403
    )
    queued = client.post(first + "/analysis?mode=full", headers=owner)
    assert queued.status_code == 202
    assert client.post(first + "/analysis", headers=owner).status_code == 409
    job_path = first + "/jobs/" + queued.json()["job_id"]
    assert client.get(job_path, headers=developer).json()["kind"] == "full"
    jobs.drain_jobs()
    result = client.get(job_path, headers=owner).json()
    assert result["status"] == "success" and result["processed"] == 1

    task = client.post(
        first + "/tasks", headers=owner, json={"title": "Verify notes"}
    ).json()
    path = f"/tasks/{task['id']}/notes"
    assert (
        client.post(first + path, headers=developer, json={"text": " "}).status_code
        == 422
    )
    assert (
        client.post(
            first + path, headers=headers["other"], json={"text": "Denied"}
        ).status_code
        == 403
    )
    assert client.get(second + path, headers=owner).status_code == 404
    created = client.post(
        first + path, headers=developer, json={"text": " Reproduced in settings. "}
    )
    assert created.status_code == 201
    assert created.json()["text"] == "Reproduced in settings."
    assert created.json()["author_email"] == "developer@test.invalid"
    assert client.get(first + path, headers=owner).json() == [created.json()]
    assert (
        client.delete(first + f"/tasks/{task['id']}", headers=owner).status_code == 204
    )
    assert client.get(first + path, headers=owner).status_code == 404
