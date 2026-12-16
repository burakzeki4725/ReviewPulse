"""Project-scoped recovery for the API and a future scheduler."""

from hashlib import sha256
from threading import Lock

from .. import database
from ..schemas import Review
from .pipeline import run_pipeline, build_results
from .review_analyzer import IncompleteAnalysis, analyze_reviews

# Prevent two requests in the local process from billing the same retry.
_run_lock = Lock()


class AnalysisConflict(Exception):
    """The supplied snapshot cannot be safely retried."""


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
    recovered = analyze_reviews([r for r in reviews if r.id in remaining])
    by_id.update({a.review_id: a for a in recovered})
    return build_results(reviews, [by_id[r.id] for r in reviews])


def run_project_analysis(reviews: list[Review], *, retry_only=False, project_id=1) -> dict:
    """Use the same entry point for manual actions and scheduled retries."""
    if not _run_lock.acquire(blocking=False):
        raise AnalysisConflict("Analysis in progress. Try again later.")
    try:
        rows = database.get_pending_rows(project_id)
        if retry_only and not rows:
            return {"status": "idle", "pending_review_ids": []}
        try:
            result = (
                _retry(reviews, rows, project_id) if retry_only else run_pipeline(reviews)
            )
        except IncompleteAnalysis as error:
            database.record_incomplete(error.completed, error.failed_ids, _snapshot(reviews), project_id)
            raise

        # Only publish tasks for a complete snapshot. Preserve the old board
        # during outages and keep retry IDs until the save succeeds.
        saved = database.publish_analysis(result["analyses"], result["tasks"], project_id)
        return {
            **result,
            "status": "success",
            "tasks": saved,
            "total_tasks": len(saved),
        }
    finally:
        _run_lock.release()
