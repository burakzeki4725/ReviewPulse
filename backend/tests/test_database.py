import json

import pytest
from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError

from backend import database, seed
from backend.models import Cluster, Project, ProjectMember
from backend.models import Review as ReviewModel
from backend.models import Task as TaskModel
from backend.schemas import Analysis, UserCreate
from backend.seed import seed_demo_data


def test_pydantic_schemas_validation():
    # Valid user password (8+ chars, letter + digit)
    u = UserCreate(email="Dev@Example.com", password="Password1")
    assert u.email == "dev@example.com"

    # Invalid user password (missing digit)
    with pytest.raises(ValidationError):
        UserCreate(email="dev@example.com", password="PasswordOnly")

    # Root cause max 200 chars (SRS FR-13)
    with pytest.raises(ValidationError):
        Analysis(
            review_id=1,
            category="Crash/Bug",
            sentiment="Negative",
            score=-0.9,
            root_cause="x" * 201,
        )


def test_relational_constraints_and_cascades(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB", tmp_path / "rel_test.db")
    # Reproduce the original three-review cascade case in a private fixture.
    rows = json.loads((seed.DATA_DIR / "sample_reviews.json").read_text())
    (tmp_path / "sample_reviews.json").write_text(json.dumps(rows[:3]))
    (tmp_path / "sample_tasks.json").write_text(
        json.dumps(
            [
                dict(
                    id=1,
                    title="Settings crash",
                    category="Crash/Bug",
                    priority="Critical",
                    review_ids=[1, 2, 3],
                )
            ]
        )
    )
    monkeypatch.setattr(seed, "DATA_DIR", tmp_path)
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
            external_id="sample-1",
            rating=1,
            text="Duplicate review",
            date="2026-12-02",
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


def test_current_demo_seed_is_exact_and_idempotent():
    expected = json.loads((seed.DATA_DIR / "sample_reviews.json").read_text())
    assert [r["id"] for r in expected] == list(range(1, 21))
    assert json.loads((seed.DATA_DIR / "sample_tasks.json").read_text()) == []
    database.init_db()
    with database.get_session_local()() as db:
        seed_demo_data(db)
        seed_demo_data(db)
        rows = db.query(ReviewModel).order_by(ReviewModel.id).all()
        assert [
            {key: getattr(row, key) for key in expected[0]} for row in rows
        ] == expected
        assert all(row.project_id == 1 and row.cluster_id is None for row in rows)
        assert db.query(TaskModel).count() == db.query(Cluster).count() == 0
        assert db.query(ProjectMember).count() == 1
