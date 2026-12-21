from contextlib import asynccontextmanager
from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.openapi.docs import get_swagger_ui_html
from .auth import current_user, membership, owner, router as auth_router
from .schemas import ProjectMemberCreate, ProjectMemberOut
from .models import User
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session, selectinload

from . import database
from .services.pending import AnalysisConflict, pending_ids, run_project_analysis
from .schemas import Analysis, AnalysisSummary, PendingState
from .database import get_db, get_session_local, init_db
from .models import Cluster, Project, ProjectMember, Review as ReviewModel, Task as TaskModel
from .schemas import ProjectCreate, ProjectOut, Review, Task, TaskCreate, TaskMove
from .seed import seed_demo_data, DATA_DIR as DATA


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    SessionLocal = get_session_local()
    with SessionLocal() as db:
        seed_demo_data(db)
    yield


app = FastAPI(title='ReviewPulse API', version='0.3.0', lifespan=lifespan,
              docs_url=None, redoc_url=None, openapi_url=None)
app.include_router(auth_router)
api = APIRouter(dependencies=[Depends(current_user)])
scoped = APIRouter(dependencies=[Depends(membership)])


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    # Do not echo submitted values or secrets in validation responses.
    return JSONResponse(status_code=422, content={"detail": [
        {"loc": e["loc"], "msg": e["msg"], "type": e["type"]} for e in exc.errors()
    ]})


@api.get("/openapi.json", include_in_schema=False)
def schema():
    return app.openapi()


@api.get("/docs", include_in_schema=False)
def docs():
    return get_swagger_ui_html(openapi_url="/openapi.json", title=app.title)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[f"http://{host}:{port}" for host in ("localhost", "127.0.0.1") for port in (3000, 3001)],
    allow_methods=['GET', 'POST', 'PATCH', 'DELETE'],
    allow_headers=['Content-Type', 'Authorization'],
)


@api.get('/health')
def health():
    return {'status': 'ok', 'mode': 'demo'}


# --- Projects ---

@api.get('/api/projects', response_model=list[ProjectOut])
def list_projects(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return db.query(Project).join(ProjectMember).filter(ProjectMember.user_id == user.id).order_by(Project.id).all()


@api.post('/api/projects', response_model=ProjectOut, status_code=201)
def create_project(body: ProjectCreate, user: User = Depends(current_user), db: Session = Depends(get_db)):
    project = Project(name=body.name, app_id=body.app_id, auto_import=body.auto_import)
    db.add(project)
    db.flush()
    db.add(ProjectMember(project_id=project.id, user_id=user.id, role="Owner"))
    db.commit()
    db.refresh(project)
    return project


@scoped.post('/api/projects/{project_id}/members', response_model=ProjectMemberOut,
             status_code=201, dependencies=[Depends(owner)])
def add_member(project_id: int, body: ProjectMemberCreate, db: Session = Depends(get_db)):
    user = db.query(User).filter_by(email=body.email.strip().lower(), active=True).first()
    if not user:
        raise HTTPException(404, "Registered user not found")
    if db.get(ProjectMember, (user.id, project_id)):
        raise HTTPException(409, "Already a member")
    member = ProjectMember(user_id=user.id, project_id=project_id, role=body.role)
    db.add(member)
    db.commit()
    return member


# --- Reviews ---

@scoped.get('/api/projects/{project_id}/reviews', response_model=list[Review],
         response_model_exclude={"__all__": {"status", "cluster_id", "project_id"}})
def list_reviews(project_id: int, db: Session = Depends(get_db)):
    project = db.query(Project).filter_by(id=project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail='Project not found')
    return (
        db.query(ReviewModel)
        .filter_by(project_id=project_id)
        .order_by(ReviewModel.id)
        .all()
    )


# --- Tasks & Kanban Board ---

@scoped.get('/api/projects/{project_id}/tasks', response_model=list[Task])
def list_tasks(project_id: int, db: Session = Depends(get_db)):
    project = db.query(Project).filter_by(id=project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail='Project not found')
    return (
        db.query(TaskModel)
        .options(selectinload(TaskModel.cluster).selectinload(Cluster.reviews),
                 selectinload(TaskModel.cluster).selectinload(Cluster.sources))
        .filter_by(project_id=project_id)
        .order_by(TaskModel.id)
        .all()
    )


@scoped.post('/api/projects/{project_id}/tasks', response_model=Task, status_code=201)
def create_task(project_id: int, body: TaskCreate, db: Session = Depends(get_db)):
    project = db.query(Project).filter_by(id=project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail='Project not found')
    if body.assignee_id is not None and not db.get(ProjectMember, (body.assignee_id, project_id)):
        raise HTTPException(422, "Assignee must be a project member")
    if body.review_ids:
        linked = Task(id=0, project_id=project_id, **body.model_dump())
        try:
            return database.save_generated_tasks([linked], project_id)[0]
        except database.ClusterConflict as error:
            raise HTTPException(409, str(error)) from None
    task = TaskModel(
        project_id=project_id,
        title=body.title,
        description=body.description,
        category=body.category,
        priority=body.priority,
        status=body.status,
        assignee_id=body.assignee_id,
        due_date=body.due_date,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


@scoped.patch('/api/projects/{project_id}/tasks/{task_id}/status', response_model=Task)
def move_task(project_id: int, task_id: int, body: TaskMove, db: Session = Depends(get_db)):
    task = (
        db.query(TaskModel)
        .options(selectinload(TaskModel.cluster).selectinload(Cluster.reviews),
                 selectinload(TaskModel.cluster).selectinload(Cluster.sources))
        .filter_by(id=task_id, project_id=project_id)
        .first()
    )
    if not task:
        raise HTTPException(status_code=404, detail='Task not found')
    task.status = body.status
    db.commit()
    db.refresh(task)
    return task


def reviews(project_id=1):
    with get_session_local()() as db:
        return database.ai_inputs(db, project_id)[0]


AI = '/api/projects/{project_id}'


@scoped.get(AI + '/analyses', response_model=list[Analysis])
def analyses(project_id: int, db: Session = Depends(get_db)):
    if db.get(Project, project_id) is None:
        raise HTTPException(404, 'Project not found')
    return database.get_saved_analyses(project_id)


@scoped.get(AI + '/analyses/pending', response_model=PendingState)
def list_pending(project_id: int, db: Session = Depends(get_db)):
    if db.get(Project, project_id) is None:
        raise HTTPException(404, 'Project not found')
    ids = pending_ids(project_id)
    return {"status": "Pending analysis" if ids else "idle", "pending_review_ids": ids}


@scoped.post(AI + '/analyses/retry', response_model=AnalysisSummary | PendingState, dependencies=[Depends(owner)])
def retry_pending(project_id: int):
    return _analyze(project_id, retry_only=True)


@scoped.post(AI + '/analyze', response_model=AnalysisSummary, dependencies=[Depends(owner)])
def analyze_project(project_id: int):
    return _analyze(project_id, retry_only=False)


def _analyze(project_id, *, retry_only):
    try:
        return run_project_analysis(reviews(project_id), project_id=project_id,
                                    retry_only=retry_only, check_snapshot=True)
    except (AnalysisConflict, database.ClusterConflict) as error:
        raise HTTPException(409, str(error)) from None
    except RuntimeError:
        raise HTTPException(503, "AI analysis is temporarily unavailable. Check backend configuration and pending reviews.") from None


app.include_router(api)
app.include_router(scoped)
