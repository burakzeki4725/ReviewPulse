import json
import os
from pathlib import Path

from sqlalchemy.orm import Session

from .database import get_session_local, init_db
from .models import Cluster, Project, ProjectMember, Review, Task, User

DATA_DIR = Path(__file__).resolve().parents[1] / "data"


def seed_demo_data(db: Session) -> None:
    """Populate relational SQLite tables with initial demo project, reviews, and tasks."""
    # 1. Demo PM user
    demo_user = db.query(User).filter_by(email="pm@reviewpulse.local").first()
    if not demo_user:
        from .auth import hash_password
        from .schemas import UserCreate

        password = os.getenv("REVIEWPULSE_DEMO_PASSWORD")
        if password:
            UserCreate(email="pm@reviewpulse.local", password=password)
        demo_user = User(
            email="pm@reviewpulse.local",
            password_hash=hash_password(password) if password else "!",
            active=True,
            is_admin=False,
        )
        db.add(demo_user)
        db.flush()

    # 2. Demo Project (id=1 for backward compatibility with /api/projects/1/...)
    project = db.query(Project).filter_by(id=1).first()
    if not project:
        project = Project(
            id=1,
            name="ReviewPulse Demo App",
            app_id="123456789",
            auto_import=True,
        )
        db.add(project)
        db.flush()

    membership = (
        db.query(ProjectMember)
        .filter_by(user_id=demo_user.id, project_id=project.id)
        .first()
    )
    if not membership:
        db.add(ProjectMember(user_id=demo_user.id, project_id=project.id, role="Owner"))

    # 4. Sample Reviews
    reviews_path = DATA_DIR / "sample_reviews.json"
    if reviews_path.exists():
        for item in json.loads(reviews_path.read_text(encoding="utf-8")):
            ext_id = f"sample-{item['id']}"
            exists = (
                db.query(Review)
                .filter_by(project_id=project.id, external_id=ext_id)
                .first()
            )
            if not exists:
                db.add(
                    Review(
                        id=item["id"],
                        project_id=project.id,
                        cluster_id=None,
                        external_id=ext_id,
                        rating=item["rating"],
                        title=item.get("title", ""),
                        text=item["text"],
                        date=item["date"],
                        app_version=item.get("app_version", ""),
                        country=item.get("country", ""),
                        source=item.get("source", "synthetic"),
                        status="Imported",
                    )
                )
        db.flush()

    db.flush()
    # Only reviews explicitly listed on a sample card belong to its cluster.
    tasks_path = DATA_DIR / "sample_tasks.json"
    if tasks_path.exists():
        for item in json.loads(tasks_path.read_text(encoding="utf-8")):
            exists = db.query(Task).filter_by(id=item["id"]).first()
            if not exists:
                cluster = None
                if ids := item.get("review_ids"):
                    reviews = (
                        db.query(Review)
                        .filter_by(project_id=project.id)
                        .filter(Review.id.in_(ids))
                        .all()
                    )
                    if len(reviews) != len(ids) or any(r.cluster_id for r in reviews):
                        raise ValueError("Invalid or overlapping seed links")
                    cluster = Cluster(
                        project_id=project.id, title=item["title"], reviews=reviews
                    )
                    db.add(cluster)
                    db.flush()
                db.add(
                    Task(
                        id=item["id"],
                        project_id=project.id,
                        cluster_id=cluster.id if item.get("review_ids") else None,
                        title=item["title"],
                        description=item.get("description", ""),
                        category=item["category"],
                        priority=item["priority"],
                        status=item.get("status", "To Do"),
                        assignee_id=item.get("assignee_id"),
                        due_date=item.get("due_date"),
                    )
                )

    db.commit()


if __name__ == "__main__":
    init_db()
    SessionLocal = get_session_local()
    with SessionLocal() as session:
        seed_demo_data(session)
    print("Database initialized and seeded successfully.")
