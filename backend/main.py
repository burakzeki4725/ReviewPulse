"""Local, synchronous demo API for project 1."""
import json
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from . import database
from .schemas import Analysis, AnalysisSummary, PendingState, Review, Task, TaskMove
from .services.pending import AnalysisConflict, pending_ids, run_project_analysis

DATA = Path(__file__).resolve().parents[1] / "data"


@asynccontextmanager
async def lifespan(app):
    database.init_db()
    yield


app = FastAPI(title="ReviewPulse — local demo", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        f"http://{host}:{port}"
        for host in ("localhost", "127.0.0.1")
        for port in (3000, 3001)
    ],
    allow_methods=["GET", "POST", "PATCH"],
    allow_headers=["Content-Type"],
)


@app.get("/health")
def health():
    return {"status": "ok", "mode": "demo"}


@app.get("/api/projects/1/reviews", response_model=list[Review])
def reviews():
    return json.loads((DATA / "sample_reviews.json").read_text(encoding="utf-8"))


@app.get("/api/projects/1/tasks", response_model=list[Task])
def tasks():
    return database.get_tasks()


@app.patch("/api/projects/1/tasks/{task_id}/status", response_model=Task)
def move(task_id: int, body: TaskMove):
    task = database.move_task(task_id, body.status)
    if task is None:
        raise HTTPException(404, "Task not found")
    return task


@app.get("/api/projects/1/analyses", response_model=list[Analysis])
def analyses():
    return database.get_saved_analyses()


@app.get("/api/projects/1/analyses/pending", response_model=PendingState)
def list_pending():
    ids = pending_ids()
    return {"status": "Pending analysis" if ids else "idle", "pending_review_ids": ids}


@app.post("/api/projects/1/analyses/retry", response_model=AnalysisSummary | PendingState)
def retry_pending():
    return _analyze(retry_only=True)


@app.post("/api/projects/1/analyze", response_model=AnalysisSummary)
def analyze_project():
    return _analyze(retry_only=False)


def _analyze(*, retry_only: bool):
    project_reviews = [Review.model_validate(item) for item in reviews()]
    try:
        return run_project_analysis(project_reviews, retry_only=retry_only)
    except (AnalysisConflict, database.ClusterConflict) as error:
        raise HTTPException(409, str(error)) from None
    except RuntimeError:
        raise HTTPException(
            503, "AI analysis is temporarily unavailable. Check backend configuration and pending reviews."
        ) from None
