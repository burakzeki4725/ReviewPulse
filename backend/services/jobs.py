"""Durable analysis jobs and hourly App Store synchronization."""

import logging
import os
from datetime import datetime, timezone
from uuid import uuid4

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from sqlalchemy import exists, or_, select

from .. import database
from ..locks import ProjectBusy, project_lock
from ..models import AnalysisJob, Project, Review
from . import import_reviews, pending
from .review_analyzer import IncompleteAnalysis

LOG = logging.getLogger(__name__)
ACTIVE = ("queued", "running")


def timestamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def enqueue(db, project_id, kind, *, hour=None):
    """Call inside the project lock and transaction after authorizing the request."""
    active = db.scalar(
        select(AnalysisJob).where(
            AnalysisJob.project_id == project_id, AnalysisJob.status.in_(ACTIVE)
        )
    )
    if active:
        if active.kind == "full":
            return active
        if kind == "full" and active.kind == "sync" and not active.scheduled_hour:
            active.kind = kind
        if hour and not active.scheduled_hour:
            active.scheduled_hour = hour
        if kind in ("feed", "hourly") and active.kind == "sync":
            active.kind = kind
        elif kind == "feed" and active.kind == "hourly":
            active.kind = "feed"
        return active
    job = AnalysisJob(
        id=uuid4().hex,
        project_id=project_id,
        kind=kind,
        status="queued",
        created_at=timestamp(),
        scheduled_hour=hour,
    )
    db.add(job)
    db.flush()
    return job


def schedule_hourly():
    hour = timestamp()[:13]
    needs_analysis = exists(
        select(Review.id).where(
            Review.project_id == Project.id,
            Review.status.in_(["Imported", "Pending analysis"]),
        )
    )
    # Previously created demo project 1 uses a placeholder Apple ID.
    feed_enabled = Project.auto_import.is_(True) & or_(
        Project.id != 1, Project.app_id != "123456789"
    )
    already_queued = exists(
        select(AnalysisJob.id).where(
            AnalysisJob.project_id == Project.id, AnalysisJob.scheduled_hour == hour
        )
    )
    with database.get_session_local()() as db:
        candidates = db.scalars(
            select(Project.id).where(or_(feed_enabled, needs_analysis), ~already_queued)
        ).all()
    for project_id in candidates:
        try:
            with project_lock(project_id), database.get_session_local().begin() as db:
                project = db.get(Project, project_id)
                if not project or db.scalar(
                    select(AnalysisJob.id).where(
                        AnalysisJob.project_id == project_id,
                        AnalysisJob.scheduled_hour == hour,
                    )
                ):
                    continue
                if project.auto_import and (
                    project.id != 1 or project.app_id != "123456789"
                ):
                    enqueue(db, project_id, "hourly", hour=hour)
                elif db.scalar(
                    select(
                        exists(
                            select(Review.id).where(
                                Review.project_id == project_id,
                                Review.status.in_(["Imported", "Pending analysis"]),
                            )
                        )
                    )
                ):
                    enqueue(db, project_id, "sync", hour=hour)
        except ProjectBusy:
            continue


def run_job(project_id, job_id):
    """Claim a queued job or resume a job left running by a stopped worker."""
    try:
        with project_lock(project_id):
            _run_locked(project_id, job_id)
    except ProjectBusy:
        return


def _run_locked(project_id, job_id):
    with database.get_session_local().begin() as db:
        job = db.get(AnalysisJob, job_id)
        if not job or job.project_id != project_id or job.status not in ACTIVE:
            return
        project = db.get(Project, project_id)
        import_feed = job.kind == "feed" or job.kind == "hourly" and project.auto_import
        app_id = project.app_id
        full_analysis = job.kind == "full"
        # A committed feed import need not be repeated if a worker stopped during inference.
        import_feed = import_feed and not job.feed_finished
        job.status, job.started_at = "running", timestamp()

    if import_feed:
        try:
            rows, skipped = import_reviews.fetch_store_reviews(app_id)
            with database.get_session_local().begin() as db:
                counts = import_reviews.save_reviews(
                    db, project_id, rows, skipped, namespace="app_store"
                )
                job = db.get(AnalysisJob, job_id)
                job.feed_finished = True
                job.imported += counts.imported
                job.updated += counts.updated
                job.skipped += counts.skipped
        except (
            import_reviews.StoreUnavailable,
            import_reviews.StoreAppNotFound,
        ) as error:
            with database.get_session_local().begin() as db:
                job = db.get(AnalysisJob, job_id)
                job.feed_finished, job.feed_error = True, str(error)
        except Exception:
            with database.get_session_local().begin() as db:
                job = db.get(AnalysisJob, job_id)
                job.feed_finished = True
                job.feed_error = "Review import failed. Try the import again."
            LOG.warning("Review import failed for project %s", project_id)

    status, detail, processed = "success", None, 0
    try:
        if full_analysis:
            with database.get_session_local()() as db:
                reviews, _ = database.ai_inputs(db, project_id)
            result = pending.run_project_analysis(
                reviews, project_id=project_id, check_snapshot=True
            )
            processed = result["total_analyses"]
        else:
            processed = pending.sync_project(project_id)["processed"]
    except IncompleteAnalysis as error:
        status, detail = (
            "pending",
            "Some reviews await analysis. They will be retried hourly.",
        )
        processed = len(error.completed)
    except (pending.AnalysisConflict, database.ClusterConflict):
        status, detail = (
            "failed",
            "Analysis inputs or task evidence conflict. Review the project before retrying.",
        )
    except Exception:
        status, detail = (
            "failed",
            "Analysis is temporarily unavailable. Try again later.",
        )
        LOG.warning("Analysis job failed for project %s", project_id)
    with database.get_session_local().begin() as db:
        job = db.get(AnalysisJob, job_id)
        job.status = "failed" if status == "success" and job.feed_error else status
        job.error, job.processed, job.finished_at = detail, processed, timestamp()


def drain_jobs():
    with database.get_session_local()() as db:
        jobs = db.execute(
            select(AnalysisJob.project_id, AnalysisJob.id)
            .where(AnalysisJob.status.in_(ACTIVE))
            .order_by(AnalysisJob.created_at, AnalysisJob.id)
        ).all()
    for project_id, job_id in jobs:
        try:
            run_job(project_id, job_id)
        except Exception:
            LOG.warning(
                "Job worker could not update project %s; the next poll will retry",
                project_id,
            )


def start_scheduler():
    if os.getenv("REVIEWPULSE_SCHEDULER", "1") == "0":
        return None
    from .backup import daily_backup

    scheduler = BackgroundScheduler(
        timezone=timezone.utc, job_defaults={"coalesce": True}
    )
    # Retry busy projects before the next UTC hour. Each hourly job has a unique slot.
    scheduler.add_job(
        schedule_hourly,
        CronTrigger(minute="*/5", timezone=timezone.utc),
        misfire_grace_time=300,
    )
    scheduler.add_job(drain_jobs, "interval", seconds=3)
    scheduler.add_job(
        daily_backup, "interval", minutes=15, next_run_time=datetime.now(timezone.utc)
    )
    scheduler.start()
    return scheduler
