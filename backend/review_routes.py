"""Project reviews, imports, job status and AI HTTP contracts."""

from dataclasses import asdict
from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile
from starlette.formparsers import MultiPartException, MultiPartParser

from . import database
from .auth import membership, owner
from .locks import ProjectBusy, project_lock
from .models import AnalysisJob, AnalysisResult, PendingAnalysis, ProjectMember
from .models import Review as ReviewModel
from .project_routes import check_access, project_write
from .schemas import (
    Analysis,
    AnalysisCategoryUpdate,
    AnalysisSummary,
    Category,
    JobAccepted,
    JobOut,
    PendingState,
    Review,
    SentimentLabel,
    UploadAccepted,
)
from .services import import_reviews, jobs, pending

router = APIRouter(
    prefix="/api/projects/{project_id}", dependencies=[Depends(membership)]
)


@router.get(
    "/reviews",
    response_model=list[Review],
    response_model_exclude={"__all__": {"status", "cluster_id", "project_id"}},
)
def list_reviews(
    project_id: int,
    db: Session = Depends(database.get_db),
    rating: Annotated[list[int] | None, Query()] = None,
    category: Category | None = None,
    sentiment: SentimentLabel | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    app_version: str | None = None,
    page: Annotated[int | None, Query(ge=1, le=1_000_000)] = None,
    page_size: Annotated[int, Query(ge=1, le=100)] = 50,
):
    if (rating and any(item not in range(1, 6) for item in rating)) or (
        start_date and end_date and start_date > end_date
    ):
        raise HTTPException(422, "Use ratings from 1 to 5 and an ordered date range")
    query = select(ReviewModel).filter_by(project_id=project_id)
    if category or sentiment:
        query = query.join(AnalysisResult).where(ReviewModel.status == "Analysed")
        if category:
            query = query.where(AnalysisResult.category == category)
        if sentiment:
            query = query.where(AnalysisResult.sentiment == sentiment)
    if rating:
        query = query.where(ReviewModel.rating.in_(rating))
    if start_date:
        query = query.where(ReviewModel.date >= start_date.isoformat())
    if end_date:
        query = query.where(ReviewModel.date <= end_date.isoformat() + "T23:59:59~")
    if app_version is not None:
        query = query.where(ReviewModel.app_version == app_version)
    if page is not None or any(
        value is not None
        for value in (rating, category, sentiment, start_date, end_date, app_version)
    ):
        query = (
            query.order_by(ReviewModel.date.desc(), ReviewModel.id.desc())
            .limit(page_size)
            .offset(((page or 1) - 1) * page_size)
        )
    else:
        query = query.order_by(ReviewModel.id)
    return db.scalars(query).all()


class UploadTooLarge(MultiPartException):
    pass


async def _bounded_form(request):
    if (
        request.headers.get("content-type", "").split(";", 1)[0].lower()
        != "multipart/form-data"
    ):
        raise HTTPException(415, "Send one CSV or JSON file as multipart form data")

    async def stream():
        size = 0
        async for chunk in request.stream():
            size += len(chunk)
            if size > import_reviews.MAX_UPLOAD + 65536:
                raise UploadTooLarge("Upload exceeds the 10 MB file limit")
            yield chunk

    try:
        return await MultiPartParser(
            request.headers, stream(), max_files=1, max_fields=0
        ).parse()
    except UploadTooLarge as error:
        raise HTTPException(413, str(error)) from None
    except (MultiPartException, ValueError):
        raise HTTPException(
            422, "Send one CSV or JSON file in the file field"
        ) from None


def _save_upload(project_id, user_id, filename, data):
    try:
        rows, skipped = import_reviews.parse_upload(filename, data)
    except import_reviews.InvalidUpload as error:
        raise HTTPException(422, str(error)) from None
    with project_write(project_id, user_id) as db:
        counts = import_reviews.save_reviews(
            db, project_id, rows, skipped, namespace="file"
        )
        job = jobs.enqueue(db, project_id, "sync")
        return UploadAccepted(job_id=job.id, **asdict(counts))


@router.post(
    "/reviews/upload",
    response_model=UploadAccepted,
    status_code=202,
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {
                "multipart/form-data": {
                    "schema": {
                        "type": "object",
                        "required": ["file"],
                        "properties": {"file": {"type": "string", "format": "binary"}},
                    }
                }
            },
        },
    },
)
async def upload_reviews(
    project_id: int, request: Request, member: ProjectMember = Depends(owner)
):
    form = await _bounded_form(request)
    try:
        file = form.get("file")
        if not isinstance(file, UploadFile) or not file.filename:
            raise HTTPException(422, "Provide a CSV or JSON file in the file field")
        data = await file.read(import_reviews.MAX_UPLOAD + 1)
        if len(data) > import_reviews.MAX_UPLOAD:
            raise HTTPException(413, "Upload exceeds the 10 MB file limit")
        return await run_in_threadpool(
            _save_upload, project_id, member.user_id, file.filename, data
        )
    finally:
        await form.close()


@router.post("/reviews/import", response_model=JobAccepted, status_code=202)
def import_store(project_id: int, member: ProjectMember = Depends(owner)):
    with project_write(project_id, member.user_id) as db:
        return JobAccepted(job_id=jobs.enqueue(db, project_id, "feed").id)


@router.post("/analysis", response_model=JobAccepted, status_code=202)
def queue_analysis(
    project_id: int,
    mode: Literal["incremental", "full"] = "incremental",
    member: ProjectMember = Depends(owner),
):
    with project_write(project_id, member.user_id) as db:
        job = jobs.enqueue(db, project_id, "full" if mode == "full" else "sync")
        if (mode == "full") != (job.kind == "full"):
            raise HTTPException(
                409,
                "Another analysis mode is queued. Try again after that job finishes.",
            )
        return JobAccepted(job_id=job.id)


@router.get("/jobs", response_model=list[JobOut])
def list_jobs(project_id: int, db: Session = Depends(database.get_db)):
    return db.scalars(
        select(AnalysisJob)
        .filter_by(project_id=project_id)
        .order_by(AnalysisJob.created_at.desc(), AnalysisJob.id.desc())
        .limit(20)
    ).all()


@router.get("/jobs/{job_id}", response_model=JobOut)
def get_job(project_id: int, job_id: str, db: Session = Depends(database.get_db)):
    job = db.get(AnalysisJob, job_id)
    if not job or job.project_id != project_id:
        raise HTTPException(404, "Job not found")
    return job


def reviews(project_id=1):
    with database.get_session_local()() as db:
        return database.ai_inputs(db, project_id)[0]


@router.get("/analyses", response_model=list[Analysis])
def analyses(project_id: int, db: Session = Depends(database.get_db)):
    return database.project_analyses(db, project_id, current_only=True)


@router.get("/analyses/pending", response_model=PendingState)
def list_pending(project_id: int, db: Session = Depends(database.get_db)):
    ids = db.scalars(
        select(PendingAnalysis.review_id)
        .join(ReviewModel)
        .where(ReviewModel.project_id == project_id)
        .order_by(PendingAnalysis.review_id)
    ).all()
    return {"status": "Pending analysis" if ids else "idle", "pending_review_ids": ids}


@router.post("/analyses/retry", response_model=AnalysisSummary | PendingState)
def retry_pending(project_id: int, member: ProjectMember = Depends(owner)):
    return _analyze(project_id, member.user_id, retry_only=True)


@router.post("/analyze", response_model=AnalysisSummary)
def analyze_project(project_id: int, member: ProjectMember = Depends(owner)):
    return _analyze(project_id, member.user_id, retry_only=False)


def _analyze(project_id, user_id, *, retry_only):
    try:
        with project_lock(project_id):
            with database.get_session_local()() as db:
                check_access(db, project_id, user_id, only_owner=True)
            return pending.run_project_analysis(
                reviews(project_id),
                project_id=project_id,
                retry_only=retry_only,
                check_snapshot=True,
            )
    except ProjectBusy:
        raise HTTPException(
            409, "Project work is in progress. Try again later."
        ) from None
    except (pending.AnalysisConflict, database.ClusterConflict) as error:
        raise HTTPException(409, str(error)) from None
    except RuntimeError:
        raise HTTPException(
            503,
            "AI analysis is temporarily unavailable. "
            "Check backend configuration and pending reviews.",
        ) from None


@router.patch("/reviews/{review_id}/analysis/category", response_model=Analysis)
def edit_category(
    project_id: int,
    review_id: int,
    body: AnalysisCategoryUpdate,
    member: ProjectMember = Depends(owner),
):
    try:
        with project_lock(project_id):
            with database.get_session_local()() as db:
                check_access(db, project_id, member.user_id, only_owner=True)
            return pending.correct_category(project_id, review_id, body.category)
    except ProjectBusy:
        raise HTTPException(
            409, "Project work is in progress. Try again later."
        ) from None
    except (pending.AnalysisConflict, database.ClusterConflict) as error:
        raise HTTPException(409, str(error)) from None
    except LookupError:
        raise HTTPException(404, "Analysis not found") from None
