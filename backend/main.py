from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session, selectinload

from .database import get_db, get_session_local, init_db
from .models import Cluster, Project, Review as ReviewModel, Task as TaskModel
from .schemas import ProjectCreate, ProjectOut, Review, Task, TaskCreate, TaskMove
from .seed import seed_demo_data


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    SessionLocal = get_session_local()
    with SessionLocal() as db:
        seed_demo_data(db)
    yield


app = FastAPI(title='ReviewPulse API', version='0.2.0', lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=['http://localhost:3000', 'http://127.0.0.1:3000'],
    allow_methods=['GET', 'POST', 'PATCH', 'DELETE'],
    allow_headers=['*'],
)


@app.get('/health')
def health():
    return {'status': 'ok', 'mode': 'demo'}


# --- Projects ---

@app.get('/api/projects', response_model=list[ProjectOut])
def list_projects(db: Session = Depends(get_db)):
    return db.query(Project).order_by(Project.id).all()


@app.post('/api/projects', response_model=ProjectOut, status_code=201)
def create_project(body: ProjectCreate, db: Session = Depends(get_db)):
    project = Project(name=body.name, app_id=body.app_id, auto_import=body.auto_import)
    db.add(project)
    db.commit()
    db.refresh(project)
    return project


# --- Reviews ---

@app.get('/api/projects/{project_id}/reviews', response_model=list[Review])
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

@app.get('/api/projects/{project_id}/tasks', response_model=list[Task])
def list_tasks(project_id: int, db: Session = Depends(get_db)):
    project = db.query(Project).filter_by(id=project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail='Project not found')
    return (
        db.query(TaskModel)
        .options(selectinload(TaskModel.cluster).selectinload(Cluster.reviews))
        .filter_by(project_id=project_id)
        .order_by(TaskModel.id)
        .all()
    )


@app.post('/api/projects/{project_id}/tasks', response_model=Task, status_code=201)
def create_task(project_id: int, body: TaskCreate, db: Session = Depends(get_db)):
    project = db.query(Project).filter_by(id=project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail='Project not found')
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


@app.patch('/api/projects/{project_id}/tasks/{task_id}/status', response_model=Task)
def move_task(project_id: int, task_id: int, body: TaskMove, db: Session = Depends(get_db)):
    task = (
        db.query(TaskModel)
        .options(selectinload(TaskModel.cluster).selectinload(Cluster.reviews))
        .filter_by(id=task_id, project_id=project_id)
        .first()
    )
    if not task:
        raise HTTPException(status_code=404, detail='Task not found')
    task.status = body.status
    db.commit()
    db.refresh(task)
    return task
