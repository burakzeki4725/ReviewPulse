"""Temporary SQLite adapter for a single demo project."""
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from .schemas import Analysis, Status, Task

DB = Path(os.getenv("REVIEWPULSE_DB", str(Path(__file__).with_name("reviewpulse.db"))))


@contextmanager
def connection():
    db = sqlite3.connect(DB)
    db.row_factory = sqlite3.Row
    try:
        with db:
            yield db
    finally:
        db.close()


def init_db():
    with connection() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS demo_tasks (
                id INTEGER PRIMARY KEY, payload TEXT NOT NULL
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS review_analyses (
                review_id INTEGER PRIMARY KEY, payload TEXT NOT NULL
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS pending_analysis (
                review_id INTEGER PRIMARY KEY, snapshot TEXT NOT NULL
            )
        """)


def save_analyses(analyses: list[Analysis]):
    with connection() as db:
        upsert_analyses(db, analyses)


def upsert_analyses(db: sqlite3.Connection, analyses: list[Analysis]):
    db.executemany("""
        INSERT INTO review_analyses (review_id, payload) VALUES (?, ?)
        ON CONFLICT(review_id) DO UPDATE SET payload = excluded.payload
    """, [(a.review_id, a.model_dump_json()) for a in analyses])


def get_saved_analyses() -> list[Analysis]:
    with connection() as db:
        return [
            Analysis.model_validate_json(row["payload"])
            for row in db.execute("SELECT payload FROM review_analyses ORDER BY review_id")
        ]


class ClusterConflict(ValueError):
    """Multiple existing cards would need an explicit merge decision."""


def get_pending_rows():
    with connection() as db:
        return db.execute(
            "SELECT review_id, snapshot FROM pending_analysis ORDER BY review_id"
        ).fetchall()


def record_incomplete(completed: list[Analysis], failed_ids: list[int], snapshot: str):
    with connection() as db:
        db.execute("BEGIN IMMEDIATE")
        upsert_analyses(db, completed)
        db.execute("DELETE FROM pending_analysis")
        db.executemany(
            "INSERT INTO pending_analysis VALUES (?, ?)",
            [(review_id, snapshot) for review_id in failed_ids],
        )


def publish_analysis(analyses: list[Analysis], tasks: list[Task]) -> list[Task]:
    """Publish the complete demo snapshot and acknowledge retries atomically."""
    with connection() as db:
        db.execute("BEGIN IMMEDIATE")
        upsert_analyses(db, analyses)
        saved = _upsert_tasks(db, tasks)
        db.execute("DELETE FROM pending_analysis")
        return saved


def _read_tasks(db: sqlite3.Connection) -> list[Task]:
    return [
        Task.model_validate_json(row["payload"])
        for row in db.execute("SELECT payload FROM demo_tasks ORDER BY id")
    ]


def get_tasks() -> list[Task]:
    with connection() as db:
        return _read_tasks(db)


def move_task(task_id: int, status: Status) -> Task | None:
    with connection() as db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT payload FROM demo_tasks WHERE id=?", (task_id,)).fetchone()
        if not row:
            return None
        task = Task.model_validate_json(row["payload"])
        task.status = status
        db.execute("UPDATE demo_tasks SET payload=? WHERE id=?", (task.model_dump_json(), task_id))
        return task


def save_generated_tasks(tasks: list[Task]) -> list[Task]:
    with connection() as db:
        db.execute("BEGIN IMMEDIATE")
        return _upsert_tasks(db, tasks)


def _upsert_tasks(db: sqlite3.Connection, tasks: list[Task]) -> list[Task]:
    existing = {card.id: card for card in _read_tasks(db)}
    next_id = max(existing, default=0) + 1
    saved = []
    for task in tasks:
        ids = set(task.review_ids)
        same_category = [card for card in existing.values() if card.category == task.category]
        # Prefer exact matches, then an unambiguous expansion of a known cluster.
        matches = [card for card in same_category if set(card.review_ids) == ids]
        if not matches:
            matches = [
                card for card in same_category if card.review_ids and set(card.review_ids) < ids
            ]
        if len(matches) > 1:
            raise ClusterConflict("Multiple existing tasks match the generated cluster")
        if matches:
            prior = matches[0]
            card = task.model_copy(update={
                "id": prior.id,
                "status": prior.status,
                "assignee_id": prior.assignee_id,
                "due_date": prior.due_date,
            })
        else:
            card = task.model_copy(update={"id": next_id})
            next_id += 1

        db.execute("""
            INSERT INTO demo_tasks (id, payload) VALUES (?, ?)
            ON CONFLICT(id) DO UPDATE SET payload = excluded.payload
        """, (card.id, card.model_dump_json()))
        existing[card.id] = card
        saved.append(card)
    return saved
