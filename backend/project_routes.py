"""Project ownership, membership and lifecycle."""

from contextlib import contextmanager

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from . import database
from .auth import current_user, membership, owner
from .locks import ProjectBusy, project_lock
from .models import Project, ProjectMember, Task, User
from .schemas import (
    ProjectCreate,
    ProjectMemberCreate,
    ProjectMemberDetails,
    ProjectMemberOut,
    ProjectOut,
    ProjectUpdate,
)
from .services.import_reviews import StoreAppNotFound, StoreUnavailable, validate_app_id

router = APIRouter(prefix="/api/projects", dependencies=[Depends(current_user)])
scoped = APIRouter(
    prefix="/api/projects/{project_id}", dependencies=[Depends(membership)]
)


def check_access(db, project_id, user_id, *, only_owner):
    if not db.get(Project, project_id):
        raise HTTPException(404, "Project not found")
    member = db.get(ProjectMember, (user_id, project_id))
    if not member or not member.user.active:
        raise HTTPException(403, "Active project membership required")
    if only_owner and member.role != "Owner":
        raise HTTPException(403, "Project owner required")


@contextmanager
def project_write(project_id, user_id, *, only_owner=True):
    try:
        with project_lock(project_id), database.get_session_local().begin() as db:
            check_access(db, project_id, user_id, only_owner=only_owner)
            yield db
    except ProjectBusy:
        raise HTTPException(
            409, "Project work is in progress. Try again later."
        ) from None


@router.get("", response_model=list[ProjectOut])
def list_projects(
    user: User = Depends(current_user), db: Session = Depends(database.get_db)
):
    return (
        db.query(Project)
        .join(ProjectMember)
        .filter(ProjectMember.user_id == user.id)
        .order_by(Project.id)
        .all()
    )


@router.post("", response_model=ProjectOut, status_code=201)
def create_project(
    body: ProjectCreate,
    user: User = Depends(current_user),
    db: Session = Depends(database.get_db),
):
    try:
        app_id = validate_app_id(body.app_id.strip())
    except StoreAppNotFound as error:
        raise HTTPException(422, str(error)) from None
    except StoreUnavailable as error:
        raise HTTPException(503, str(error)) from None
    project = Project(name=body.name, app_id=app_id, auto_import=body.auto_import)
    db.add(project)
    db.flush()
    db.add(ProjectMember(project_id=project.id, user_id=user.id, role="Owner"))
    db.commit()
    return project


@scoped.get("", response_model=ProjectOut)
def get_project(project_id: int, db: Session = Depends(database.get_db)):
    return db.get(Project, project_id)


@scoped.patch("", response_model=ProjectOut)
def update_project(
    project_id: int, body: ProjectUpdate, member: ProjectMember = Depends(owner)
):
    with project_write(project_id, member.user_id) as db:
        project = db.get(Project, project_id)
        for field, value in body.model_dump(exclude_none=True).items():
            setattr(project, field, value)
        return project


@scoped.delete("", status_code=204)
def delete_project(project_id: int, member: ProjectMember = Depends(owner)):
    with project_write(project_id, member.user_id) as db:
        db.delete(db.get(Project, project_id))
    return Response(status_code=204)


@scoped.get("/members", response_model=list[ProjectMemberDetails])
def list_members(project_id: int, db: Session = Depends(database.get_db)):
    return (
        db.execute(
            select(
                ProjectMember.user_id,
                ProjectMember.project_id,
                ProjectMember.role,
                User.email,
                User.active,
            )
            .join(User)
            .where(ProjectMember.project_id == project_id)
            .order_by(User.email)
        )
        .mappings()
        .all()
    )


@scoped.post("/members", response_model=ProjectMemberOut, status_code=201)
def add_member(
    project_id: int, body: ProjectMemberCreate, member: ProjectMember = Depends(owner)
):
    with project_write(project_id, member.user_id) as db:
        user = db.scalar(
            select(User).filter_by(email=body.email.strip().lower(), active=True)
        )
        if not user:
            raise HTTPException(404, "Registered user not found")
        if db.get(ProjectMember, (user.id, project_id)):
            raise HTTPException(409, "Already a member")
        added = ProjectMember(user_id=user.id, project_id=project_id, role=body.role)
        db.add(added)
        return added


@scoped.delete("/members/{user_id}", status_code=204)
def remove_member(
    project_id: int, user_id: int, member: ProjectMember = Depends(owner)
):
    with project_write(project_id, member.user_id) as db:
        removed = db.get(ProjectMember, (user_id, project_id))
        if not removed:
            raise HTTPException(404, "Project member not found")
        if user_id == member.user_id:
            raise HTTPException(
                409, "Ask another project owner to remove your membership"
            )
        db.execute(
            update(Task)
            .where(Task.project_id == project_id, Task.assignee_id == user_id)
            .values(assignee_id=None)
        )
        db.delete(removed)
    return Response(status_code=204)
