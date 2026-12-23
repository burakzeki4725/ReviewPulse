"""Exercise backend policy and failure handling without a database or an external provider."""

from contextlib import contextmanager, nullcontext
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from fastapi import HTTPException
from sqlalchemy.engine import make_url

from backend import (
    admin,
    analytics_routes,
    database,
    lifecycle,
    locks,
    project_routes,
    review_routes,
    task_routes,
)
from backend.models import AnalysisJob, Project, ProjectMember, Task, User
from backend.services import backup, import_reviews, jobs, pending
from backend.services.review_analyzer import IncompleteAnalysis


def _fake_db(monkeypatch):
    session = Mock()
    factory = Mock(side_effect=lambda: nullcontext(session))
    factory.begin.side_effect = lambda: nullcontext(session)
    monkeypatch.setattr(database, "get_session_local", lambda: factory)
    return session


def test_job_enqueue_keeps_id_and_promotes_request():
    db = Mock()
    db.scalar.return_value = None
    first = jobs.enqueue(db, 8, "sync")
    assert first.status == "queued"
    db.scalar.return_value = first
    assert jobs.enqueue(db, 8, "hourly", hour="2026-12-21T04").id == first.id
    assert first.kind == "hourly" and first.scheduled_hour == "2026-12-21T04"
    assert jobs.enqueue(db, 8, "feed") is first and first.kind == "feed"
    db.add.assert_called_once_with(first)


@pytest.mark.parametrize(
    ("outcome", "expected"),
    [("success", "success"), ("partial", "pending"), ("conflict", "failed")],
)
def test_job_records_outcome_without_leaking_provider_errors(
    monkeypatch, outcome, expected
):
    job = AnalysisJob(
        id="job",
        project_id=3,
        status="queued",
        kind="feed",
        feed_finished=False,
        imported=0,
        updated=0,
        skipped=0,
    )
    db = _fake_db(monkeypatch)
    db.get.side_effect = lambda model, key: (
        job if model is AnalysisJob else Project(app_id="321")
    )

    def fetch(app_id):
        assert app_id == "321"
        return [], 0

    monkeypatch.setattr(import_reviews, "fetch_store_reviews", fetch)
    monkeypatch.setattr(
        import_reviews,
        "save_reviews",
        Mock(return_value=import_reviews.ImportCounts(1, 2, 3)),
    )
    sync = Mock(return_value={"processed": 5})
    if outcome == "partial":
        sync.side_effect = IncompleteAnalysis([], [42])
    if outcome == "conflict":
        sync.side_effect = pending.AnalysisConflict("private detail")
    monkeypatch.setattr(pending, "sync_project", sync)
    jobs._run_locked(3, "job")
    assert (job.status, job.imported, job.updated, job.skipped) == (expected, 1, 2, 3)
    assert job.finished_at and "private detail" not in (job.error or "")
    assert job.processed == (5 if outcome == "success" else 0)


def test_hourly_only_queues_eligible_project_work(monkeypatch):
    db = _fake_db(monkeypatch)
    db.scalars.return_value.all.return_value = [1, 2, 3]
    db.scalar.side_effect = [None, None, True, "already queued"]
    db.get.side_effect = [
        Project(app_id="123", auto_import=True),
        Project(app_id="321", auto_import=False),
        Project(app_id="456", auto_import=True),
    ]
    enqueue = Mock()
    monkeypatch.setattr(jobs, "enqueue", enqueue)
    monkeypatch.setattr(jobs, "project_lock", lambda project_id: nullcontext())
    jobs.schedule_hourly()
    assert [call.args[1:] for call in enqueue.call_args_list] == [
        (1, "hourly"),
        (2, "sync"),
    ]
    assert len({call.kwargs["hour"] for call in enqueue.call_args_list}) == 1


def test_postgres_lock_uses_one_connection_and_releases_on_exception(monkeypatch):
    connection = Mock(invalidated=False)
    connection.scalar.return_value = True
    engine = SimpleNamespace(
        dialect=SimpleNamespace(name="postgresql"),
        connect=lambda: nullcontext(connection),
    )
    monkeypatch.setattr(database, "get_engine", lambda: engine)
    with pytest.raises(ValueError, match="interrupted"):
        with locks.project_lock(9):
            assert locks.locked_connection.get() is connection
            assert database.get_session_local().kw["bind"] is connection
            raise ValueError("interrupted")
    assert locks.locked_connection.get() is None
    assert "pg_advisory_unlock" in str(connection.execute.call_args.args[0])
    connection.scalar.return_value = False
    with pytest.raises(locks.ProjectBusy), locks.project_lock(9):
        pytest.fail("An unavailable lock was acquired")


def test_backup_cli_passes_pg_credentials_outside_arguments(monkeypatch):
    run = Mock(return_value=SimpleNamespace(returncode=0))
    monkeypatch.setattr(backup.subprocess, "run", run)
    url = make_url(
        "postgresql://test:synthetic-only@db.invalid:5433/source?sslmode=require"
    )
    backup._postgres("pg_dump", url, "--format=custom")
    assert run.call_args.args[0] == ["pg_dump", "--format=custom"]
    env = run.call_args.kwargs["env"]
    assert (
        env["PGUSER"],
        env["PGPASSWORD"],
        env["PGHOST"],
        env["PGPORT"],
        env["PGDATABASE"],
        env["PGSSLMODE"],
    ) == ("test", "synthetic-only", "db.invalid", "5433", "source", "require")
    run.return_value.returncode = 1
    with pytest.raises(RuntimeError, match="connectivity"):
        backup._postgres("pg_dump", url)


def test_backup_publication_never_replaces_a_snapshot(tmp_path):
    snapshot = tmp_path / "snapshot"
    backup._atomic_copy(snapshot, lambda file: file.write_bytes(b"original"))
    with pytest.raises(FileExistsError):
        backup._atomic_copy(snapshot, lambda file: file.write_bytes(b"replacement"))
    assert snapshot.read_bytes() == b"original"
    assert list(tmp_path.iterdir()) == [snapshot]


@pytest.mark.parametrize(
    ("role", "active", "expected"),
    [("Developer", True, 403), ("Owner", False, 403), ("Owner", True, None)],
)
def test_project_write_checks_owner_and_active_account(role, active, expected):
    member = ProjectMember(role=role, user=User(active=active))
    db = Mock()
    db.get.side_effect = [Project(), member]
    if expected is None:
        project_routes.check_access(db, 1, 2, only_owner=True)
    else:
        with pytest.raises(HTTPException) as caught:
            project_routes.check_access(db, 1, 2, only_owner=True)
        assert caught.value.status_code == expected


def test_review_write_converts_lock_contention_to_conflict(monkeypatch):
    @contextmanager
    def busy(project_id):
        raise locks.ProjectBusy
        yield

    monkeypatch.setattr(review_routes, "project_lock", busy)
    with pytest.raises(HTTPException) as caught:
        review_routes._analyze(5, 4, retry_only=True)
    assert caught.value.status_code == 409


def test_task_list_and_csv_share_displayed_filters():
    db = Mock()
    db.scalars.return_value = [
        Task(
            title="=Example",
            description="Performance",
            priority="Low",
            category="Crash/Bug",
            status="To Do",
        ),
        Task(
            title="Exclude",
            description="Other",
            priority="Severe",
            category="Other",
            status="To Do",
        ),
    ]
    rows = task_routes.list_tasks(
        3, db, category="Crash/Bug", priority="Low", search="performance"
    )
    assert [row.title for row in rows] == ["=Example"]
    csv = task_routes.export_tasks(
        3, db, category="Crash/Bug", priority="Low", search="performance"
    )
    assert b"'=Example,Crash/Bug,Low,To Do,0" in csv.body
    assert b"Exclude" not in csv.body


def test_analytics_combines_weighted_weekly_scores_and_skips_legacy_dates():
    weekly = analytics_routes._weekly_scores(
        [
            ("2026-12-15", -1.0, 2),
            ("2026-12-18", 1.0, 5),
            ("2026-12-20", 1.0, 1),
            ("legacy-date", 5.0, 8),
        ]
    )
    assert weekly == [{"week_start": "2026-12-14", "mean_score": 0.125}]


def test_startup_rejects_old_schema_before_writing(monkeypatch):
    engine = SimpleNamespace(dialect=SimpleNamespace(name="sqlite"))
    monkeypatch.setattr(database, "get_engine", lambda: engine)
    monkeypatch.setattr(lifecycle, "project_lock", lambda key, wait: nullcontext())
    inspector = Mock()
    inspector.has_table.side_effect = lambda table: table == "tasks"
    inspector.get_columns.return_value = [{"name": "payload"}]
    monkeypatch.setattr(lifecycle, "inspect", lambda engine: inspector)
    create = Mock()
    monkeypatch.setattr(database, "init_db", create)
    with pytest.raises(RuntimeError, match="Older schema for tasks"):
        lifecycle.initialize()
    create.assert_not_called()


def test_admin_requires_key_encryption_to_be_configured(monkeypatch):
    monkeypatch.delenv("REVIEWPULSE_SETTINGS_KEY", raising=False)
    with pytest.raises(HTTPException) as caught:
        admin.set_key(admin.GeminiKeyUpdate(key="test-value"))
    assert caught.value.status_code == 503
    assert "test-value" not in str(caught.value.detail)
