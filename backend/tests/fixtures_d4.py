"""Explicit relational fixture setup for tests that do not start the API."""

from backend import database
from backend.models import ProjectMember, User
from backend.seed import seed_demo_data


def prepare_board(*, assignee=False):
    database.init_db()
    with database.get_session_local()() as db:
        seed_demo_data(db)
        if assignee:
            db.add(User(id=7, email="fixture@example.org", password_hash="disabled"))
            db.flush()
            db.add(ProjectMember(project_id=1, user_id=7, role="Developer"))
            db.commit()


def owner_headers():
    """Real signed token for the owner created in each disposable DB."""
    from backend.auth import issue_token

    return {"Authorization": f"Bearer {issue_token(1)}"}
