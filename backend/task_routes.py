"""Project-scoped board data and owner-managed task edits."""

import csv
import io

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from . import database
from .auth import membership, owner
from .models import (
    Cluster,
    ClusterSource,
    DismissedTask,
    ProjectMember,
    TaskCustomization,
    TaskNote,
    User,
)
from .models import Review as ReviewModel
from .models import Task as TaskModel
from .project_routes import project_write
from .schemas import (
    Category,
    Priority,
    Review,
    Task,
    TaskCreate,
    TaskMove,
    TaskNoteCreate,
    TaskNoteOut,
    TaskUpdate,
)

router = APIRouter(
    prefix="/api/projects/{project_id}/tasks", dependencies=[Depends(membership)]
)
TASK_EVIDENCE = (
    selectinload(TaskModel.cluster).selectinload(Cluster.reviews),
    selectinload(TaskModel.cluster).selectinload(Cluster.sources),
)


def _items(db, project_id, category, priority, assignee_id, search):
    query = (
        select(TaskModel)
        .where(TaskModel.project_id == project_id)
        .options(*TASK_EVIDENCE)
    )
    # Filter displayed fields so manual overrides are reflected here and in export.
    if assignee_id is not None:
        query = query.where(TaskModel.assignee_id == assignee_id)
    for task in db.scalars(query.order_by(TaskModel.id)):
        if (
            category
            and task.display_category != category
            or priority
            and task.display_priority != priority
        ):
            continue
        if (
            search
            and search.casefold()
            not in (task.display_title + "\n" + task.display_description).casefold()
        ):
            continue
        yield task


def _task(db, project_id, task_id):
    task = db.scalar(
        select(TaskModel)
        .filter_by(id=task_id, project_id=project_id)
        .options(*TASK_EVIDENCE)
    )
    if not task:
        raise HTTPException(404, "Task not found")
    return task


def _check_assignee(db, project_id, assignee_id):
    if assignee_id is not None:
        member = db.get(ProjectMember, (assignee_id, project_id))
        if not member or not member.user.active:
            raise HTTPException(422, "Assignee must be an active project member")


@router.get("", response_model=list[Task])
def list_tasks(
    project_id: int,
    db: Session = Depends(database.get_db),
    category: Category | None = None,
    priority: Priority | None = None,
    assignee_id: int | None = None,
    search: str | None = None,
):
    return list(_items(db, project_id, category, priority, assignee_id, search))


def _csv_text(value):
    if value.lstrip().startswith(("=", "+", "-", "@")) or value.startswith(
        ("\r", "\n", "\t")
    ):
        return "'" + value
    return value


@router.get("/export.csv")
def export_tasks(
    project_id: int,
    db: Session = Depends(database.get_db),
    category: Category | None = None,
    priority: Priority | None = None,
    assignee_id: int | None = None,
    search: str | None = None,
):
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(("title", "category", "priority", "status", "review_count"))
    for task in _items(db, project_id, category, priority, assignee_id, search):
        writer.writerow(
            (
                _csv_text(task.display_title),
                task.display_category,
                task.display_priority,
                task.status,
                len(task.review_ids),
            )
        )
    return Response(
        output.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="reviewpulse-tasks.csv"'},
    )


@router.get("/{task_id}", response_model=Task)
def get_task(project_id: int, task_id: int, db: Session = Depends(database.get_db)):
    return _task(db, project_id, task_id)


@router.get("/{task_id}/reviews", response_model=list[Review])
def task_evidence(
    project_id: int, task_id: int, db: Session = Depends(database.get_db)
):
    ids = _task(db, project_id, task_id).review_ids
    rows = db.scalars(
        select(ReviewModel).where(
            ReviewModel.project_id == project_id, ReviewModel.id.in_(ids)
        )
    )
    indexed = {row.id: row for row in rows}
    return [indexed[item] for item in ids if item in indexed]


@router.post("", response_model=Task, status_code=201)
def create_task(
    project_id: int, body: TaskCreate, member: ProjectMember = Depends(membership)
):
    with project_write(project_id, member.user_id, only_owner=False) as db:
        _check_assignee(db, project_id, body.assignee_id)
        task = TaskModel(
            project_id=project_id, **body.model_dump(exclude={"review_ids"})
        )
        if body.review_ids:
            ids = db.scalars(
                select(ReviewModel.id).where(
                    ReviewModel.project_id == project_id,
                    ReviewModel.id.in_(body.review_ids),
                )
            ).all()
            if len(ids) != len(body.review_ids):
                raise HTTPException(409, "Unknown or out-of-project review")
            task.cluster = Cluster(
                project_id=project_id,
                title=body.title,
                sources=[
                    ClusterSource(review_id=rid, position=position)
                    for position, rid in enumerate(body.review_ids)
                ],
            )
            task.customization = TaskCustomization(manual=True, fields={})
        db.add(task)
        db.flush()
        return Task.model_validate(task)


@router.patch("/{task_id}/status", response_model=Task)
def move_task(
    project_id: int,
    task_id: int,
    body: TaskMove,
    db: Session = Depends(database.get_db),
):
    task = _task(db, project_id, task_id)
    task.status = body.status
    db.commit()
    return task


@router.patch("/{task_id}", response_model=Task)
def update_task(
    project_id: int,
    task_id: int,
    body: TaskUpdate,
    member: ProjectMember = Depends(owner),
):
    with project_write(project_id, member.user_id) as db:
        task = _task(db, project_id, task_id)
        changes = body.model_dump(exclude_unset=True)
        if "assignee_id" in changes:
            _check_assignee(db, project_id, changes["assignee_id"])
        display = {
            key: value
            for key, value in changes.items()
            if key in ("title", "description", "category", "priority")
            and value is not None
        }
        if (
            display
            and task.cluster_id
            and not (task.customization and task.customization.manual)
        ):
            if not task.customization:
                task.customization = TaskCustomization(manual=False, fields={})
            task.customization.fields = {**task.customization.fields, **display}
        else:
            for key, value in display.items():
                setattr(task, key, value)
            if "title" in display and task.cluster:
                task.cluster.title = task.title
        for key in ("assignee_id", "due_date", "status"):
            if key in changes and (changes[key] is not None or key != "status"):
                setattr(task, key, changes[key])
        return Task.model_validate(task)


@router.delete("/{task_id}", status_code=204)
def delete_task(project_id: int, task_id: int, member: ProjectMember = Depends(owner)):
    with project_write(project_id, member.user_id) as db:
        task = _task(db, project_id, task_id)
        cluster = task.cluster
        if task.review_ids and not (task.customization and task.customization.manual):
            db.merge(
                DismissedTask(
                    project_id=project_id,
                    signature=database.task_signature(task.category, task.review_ids),
                )
            )
        db.delete(task)
        db.flush()
        if cluster and not db.scalar(
            select(TaskModel.id).filter_by(cluster_id=cluster.id).limit(1)
        ):
            db.delete(cluster)
    return Response(status_code=204)


@router.get("/{task_id}/notes", response_model=list[TaskNoteOut])
def list_notes(project_id: int, task_id: int, db: Session = Depends(database.get_db)):
    _task(db, project_id, task_id)
    rows = db.execute(
        select(
            TaskNote.id,
            User.email.label("author_email"),
            TaskNote.text,
            TaskNote.created_at,
        )
        .outerjoin(User)
        .where(TaskNote.task_id == task_id)
        .order_by(TaskNote.id.desc())
        .limit(100)
    )
    return list(reversed(rows.mappings().all()))


@router.post("/{task_id}/notes", response_model=TaskNoteOut, status_code=201)
def add_note(
    project_id: int,
    task_id: int,
    body: TaskNoteCreate,
    member: ProjectMember = Depends(membership),
):
    with project_write(project_id, member.user_id, only_owner=False) as db:
        _task(db, project_id, task_id)
        note = TaskNote(task_id=task_id, author_id=member.user_id, text=body.text)
        db.add(note)
        db.flush()
        return TaskNoteOut(
            id=note.id,
            author_email=db.get(User, member.user_id).email,
            text=note.text,
            created_at=note.created_at,
        )
