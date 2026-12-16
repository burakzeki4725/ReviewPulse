import pytest
from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError

from backend import database
from backend.models import AnalysisResult, Cluster, Project, ProjectMember, Review as ReviewModel, Task as TaskModel, User
from backend.schemas import Analysis, Review, Task, UserCreate
from backend.seed import seed_demo_data


def test_pydantic_schemas_validation():
    # Valid user password (8+ chars, letter + digit)
    u = UserCreate(email='Dev@Example.com', password='Password1')
    assert u.email == 'dev@example.com'

    # Invalid user password (missing digit)
    with pytest.raises(ValidationError):
        UserCreate(email='dev@example.com', password='PasswordOnly')

    # Root cause max 200 chars (SRS FR-13)
    with pytest.raises(ValidationError):
        Analysis(
            review_id=1,
            category='Crash/Bug',
            sentiment='Negative',
            score=-0.9,
            root_cause='x' * 201,
        )


def test_relational_constraints_and_cascades(tmp_path, monkeypatch):
    monkeypatch.setattr(database, 'DB', tmp_path / 'rel_test.db')
    database.init_db()
    SessionLocal = database.get_session_local()

    with SessionLocal() as db:
        seed_demo_data(db)

        # Verify seeded relational records
        project = db.query(Project).filter_by(id=1).first()
        assert project is not None
        assert len(project.reviews) == 3
        assert len(project.tasks) == 1
        assert project.tasks[0].review_ids == [1, 2, 3]

        # FR-9: Duplicate external_id within the same project must fail
        dup_review = ReviewModel(
            project_id=1,
            external_id='sample-1',
            rating=1,
            text='Duplicate review',
            date='2026-12-02',
        )
        db.add(dup_review)
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()

        # US-17 & SDD 3.5.1: Deleting a task must preserve its linked reviews
        task = db.query(TaskModel).filter_by(id=1).first()
        db.delete(task)
        db.commit()
        assert db.query(TaskModel).count() == 0
        assert db.query(ReviewModel).count() == 3

        # NFR-12: Deleting a project must cascade-delete all reviews, clusters, and memberships
        db.delete(project)
        db.commit()
        assert db.query(ReviewModel).count() == 0
        assert db.query(Cluster).count() == 0
        assert db.query(ProjectMember).count() == 0
