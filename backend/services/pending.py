"""Project-scoped recovery for the API and a future scheduler."""

from contextlib import contextmanager
from hashlib import sha256
from threading import Lock
from weakref import WeakValueDictionary

from .. import database
from ..schemas import Analysis, AnalysisCategoryUpdate, Review
from .pipeline import build_results, run_pipeline
from .privacy import fingerprint
from .profiling import stage
from .review_analyzer import IncompleteAnalysis, analyze_reviews

# Prevent two requests in the local process from billing the same retry.
_run_lock = Lock()
_locks = WeakValueDictionary({1: _run_lock})
_registry_lock = Lock()


@contextmanager
def _exclusive(project_id):
    if type(project_id) is not int or project_id <= 0:
        raise ValueError("Invalid project ID")
    with _registry_lock:
        lock = _locks.setdefault(project_id, Lock())
    if not lock.acquire(blocking=False):
        raise AnalysisConflict("Analysis in progress. Try again later.")
    try:
        yield
    finally:
        lock.release()


def _keep_edits(items, previous):
    result = []
    for item in items:
        old = previous.get(item.review_id)
        if old and old.user_edited is True:
            item = item.model_copy(
                update={"category": old.category, "user_edited": True}
            )
        result.append(item)
    return result


def _changed(reviews, versions, saved, pending):
    return [
        r
        for r in reviews
        if r.id in pending or r.id not in saved or versions.get(r.id) != fingerprint(r)
    ]


class AnalysisConflict(Exception):
    """A project is busy or the supplied snapshot is inconsistent."""


def _snapshot(reviews: list[Review]) -> str:
    digest = sha256()
    for review in reviews:
        digest.update(review.model_dump_json(exclude={"status", "cluster_id"}).encode())
    return digest.hexdigest()


def pending_ids(project_id=1) -> list[int]:
    return [row["review_id"] for row in database.get_pending_rows(project_id)]


def _retry(reviews: list[Review], rows, project_id) -> dict:
    snapshot = _snapshot(reviews)
    if any(row["snapshot"] != snapshot for row in rows):
        raise AnalysisConflict("Reviews changed. Run a full analysis.")
    remaining = {row["review_id"] for row in rows}
    by_id = {a.review_id: a for a in database.get_saved_analyses(project_id)}
    if any(r.id not in by_id and r.id not in remaining for r in reviews):
        raise AnalysisConflict("Incomplete snapshot. Run a full analysis.")
    with stage("analysis_ms"):
        recovered = analyze_reviews([r for r in reviews if r.id in remaining])
    by_id.update({a.review_id: a for a in _keep_edits(recovered, by_id)})
    return build_results(reviews, [by_id[r.id] for r in reviews])


def run_project_analysis(
    reviews: list[Review], *, retry_only=False, project_id=1, check_snapshot=False
) -> dict:
    """Explicit full refresh or strict retry of an unchanged snapshot."""
    with _exclusive(project_id):
        guard = (
            {"expected": {r.id: fingerprint(r) for r in reviews}}
            if check_snapshot
            else {}
        )
        rows = database.get_pending_rows(project_id)
        if retry_only and not rows:
            return {"status": "idle", "pending_review_ids": []}
        try:
            with stage("compute_ms"):
                result = (
                    _retry(reviews, rows, project_id)
                    if retry_only
                    else run_pipeline(reviews)
                )
                if reviews and not retry_only:
                    old = {
                        a.review_id: a
                        for a in database.get_saved_analyses(project_id)
                        if a.user_edited
                    }
                    if old:
                        result = build_results(
                            reviews, _keep_edits(result["analyses"], old)
                        )
        except IncompleteAnalysis as error:
            snapshot = _snapshot(reviews)
            with stage("persistence_ms"):
                database.record_incomplete(
                    error.completed, error.failed_ids, snapshot, project_id, **guard
                )
            raise

        # Only publish tasks for a complete snapshot. Preserve the old board
        # during outages and keep retry IDs until the save succeeds.
        with stage("persistence_ms"):
            saved = database.publish_analysis(
                result["analyses"], result["tasks"], project_id, **guard
            )
        return {
            **result,
            "status": "success",
            "tasks": saved,
            "total_tasks": len(saved),
        }


def sync_project(project_id: int) -> dict:
    """Incremental import/scheduler entry. Never hold a session during inference."""
    from ..models import Project

    with _exclusive(project_id):
        with database.get_session_local()() as db:
            if db.get(Project, project_id) is None:
                raise LookupError("Project not found")
            reviews, versions = database.ai_inputs(db, project_id)
        saved = {a.review_id: a for a in database.get_saved_analyses(project_id)}
        delta = _changed(reviews, versions, saved, set(pending_ids(project_id)))
        if not delta:
            return {"status": "idle", "processed": 0, "pending_review_ids": []}

        expected = {r.id: fingerprint(r) for r in reviews}
        try:
            with stage("compute_ms"):
                with stage("analysis_ms"):
                    fresh = analyze_reviews(delta)
                if [a.review_id for a in fresh] != [r.id for r in delta]:
                    raise AnalysisConflict("Incomplete or unordered analysis")
                fresh = _keep_edits(fresh, saved)
                saved.update({a.review_id: a for a in fresh})
                result = build_results(reviews, [saved[r.id] for r in reviews])
        except IncompleteAnalysis as exc:
            with stage("persistence_ms"):
                database.record_incomplete(
                    exc.completed,
                    exc.failed_ids,
                    _snapshot(reviews),
                    project_id,
                    expected=expected,
                )
            raise
        with stage("persistence_ms"):
            cards = database.publish_analysis(
                fresh, result["tasks"], project_id, expected=expected
            )
        return {
            **result,
            "status": "success",
            "processed": len(delta),
            "tasks": cards,
            "pending_review_ids": [],
        }


def correct_category(project_id: int, review_id: int, category: str) -> Analysis:
    """Authorized callers only. Rebuild a current board locally in the same transaction."""
    from ..models import Review as Source

    category = AnalysisCategoryUpdate(category=category).category
    with _exclusive(project_id), database.get_session_local().begin() as db:
        row = db.get(Source, review_id)
        if row is None or row.project_id != project_id or row.analysis is None:
            raise LookupError("Analysis not found")
        row.analysis.category = category
        row.analysis.user_edited = True
        db.flush()
        reviews, versions = database.ai_inputs(db, project_id)
        saved = database.project_analyses(db, project_id)
        by_id = {a.review_id: a for a in saved}
        if not _changed(
            reviews,
            versions,
            by_id,
            {r.id for r in reviews if r.status == "Pending analysis"},
        ):
            result = build_results(reviews, saved)
            database.reconcile_tasks(db, project_id, result["tasks"])
        return by_id[review_id]
