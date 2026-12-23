"""Initialize the relational schema once per deployment and preserve existing data."""

import os

from sqlalchemy import inspect, select

from . import database
from .locks import project_lock
from .models import AppSetting, Project, User
from .seed import seed_demo_data


def initialize():
    engine = database.get_engine()
    sqlite = engine.dialect.name == "sqlite"
    if not sqlite and not os.getenv("REVIEWPULSE_JWT_SECRET"):
        raise RuntimeError(
            "Configure REVIEWPULSE_JWT_SECRET before starting PostgreSQL workers"
        )
    with project_lock(0, wait=True):
        inspector = inspect(engine)
        for table in database.Base.metadata.sorted_tables:
            if not inspector.has_table(table.name):
                continue
            columns = {column["name"] for column in inspector.get_columns(table.name)}
            if not set(table.c.keys()).issubset(columns):
                raise RuntimeError(
                    f"Older schema for {table.name}. "
                    "Back up and migrate it before starting ReviewPulse."
                )
        database.init_db()
        with database.get_session_local().begin() as db:
            if db.get(AppSetting, "initialized"):
                return
            db.add(AppSetting(key="initialized", value="1"))
            new_database = not (
                db.scalar(select(Project.id).limit(1))
                or db.scalar(select(User.id).limit(1))
            )
            if (
                new_database
                and os.getenv("REVIEWPULSE_SEED_DEMO", "1" if sqlite else "0") == "1"
            ):
                if not sqlite:
                    raise RuntimeError("Demo seeding requires a SQLite database")
                seed_demo_data(db)
