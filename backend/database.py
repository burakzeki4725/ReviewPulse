import os
from functools import lru_cache
from sqlalchemy import delete, select, update
from sqlalchemy.orm import selectinload
from sqlalchemy.pool import NullPool

from .schemas import Analysis, Task
from pathlib import Path
from typing import Generator
from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

# Default SQLite path (also monkeypatched in tests via database.DB)
DB = Path(os.getenv('REVIEWPULSE_DB', str(Path(__file__).with_name('reviewpulse.db'))))


class Base(DeclarativeBase):
    pass


@event.listens_for(Engine, 'connect')
def _set_sqlite_pragma(dbapi_connection, connection_record):
    """Ensure SQLite enforces ON DELETE CASCADE / SET NULL foreign key rules."""
    module_name = getattr(type(dbapi_connection), '__module__', '')
    if 'sqlite3' in module_name:
        cursor = dbapi_connection.cursor()
        cursor.execute('PRAGMA foreign_keys=ON')
        cursor.close()


def get_database_url() -> str:
    """Use DATABASE_URL (e.g. PostgreSQL in production) or local SQLite DB path."""
    env_url = os.getenv('DATABASE_URL')
    if env_url:
        return env_url
    return f'sqlite:///{Path(DB).as_posix()}'


def get_engine() -> Engine:
    return _engine(get_database_url())


@lru_cache(maxsize=8)
def _engine(url):
    connect_args = {'check_same_thread': False} if url.startswith('sqlite') else {}
    return create_engine(url, connect_args=connect_args, future=True, **({"poolclass": NullPool} if url.startswith("sqlite:///") and not url.endswith(":memory:") else {}))


def get_session_local():
    return sessionmaker(bind=get_engine(), autoflush=False, autocommit=False, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    SessionLocal = get_session_local()
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create all relational tables defined in backend.models."""
    from . import models  # noqa: F401
    engine = get_engine()
    Base.metadata.create_all(bind=engine)


class ClusterConflict(ValueError):
    """Reject ambiguous merges without partially publishing the snapshot."""


def get_saved_analyses(project_id=1):
    from .models import AnalysisResult, Review
    with get_session_local()() as db:
        rows = db.scalars(select(AnalysisResult).join(Review).where(
            Review.project_id == project_id).order_by(AnalysisResult.review_id))
        return [Analysis.model_validate(r).model_copy(update={"id": None}) for r in rows]


def _upsert_analyses(db, project_id, analyses):
    from .models import Review, AnalysisResult
    reviews = {r.id: r for r in db.scalars(select(Review).where(
        Review.project_id == project_id, Review.id.in_([a.review_id for a in analyses])
    ).options(selectinload(Review.analysis)))}
    for a in analyses:
        review = reviews[a.review_id]
        if review.analysis is None:
            review.analysis = AnalysisResult(review_id=review.id)
        for key in ("category", "sentiment", "score", "root_cause"):
            setattr(review.analysis, key, getattr(a, key))
        review.status = "Analysed"


def save_analyses(analyses, project_id=1):
    with get_session_local().begin() as db:
        _upsert_analyses(db, project_id, analyses)


def get_pending_rows(project_id=1):
    from .models import Review, PendingAnalysis as Queue
    with get_session_local()() as db:
        return db.execute(select(Queue.review_id, Queue.snapshot).join(Review).where(
            Review.project_id == project_id).order_by(Queue.review_id)).mappings().all()


def _clear_pending(db, project_id):
    from .models import Review, PendingAnalysis as Queue
    db.execute(delete(Queue).where(Queue.review_id.in_(
        select(Review.id).where(Review.project_id == project_id))))


def record_incomplete(completed, failed_ids, snapshot, project_id=1):
    from .models import Review, PendingAnalysis
    with get_session_local().begin() as db:
        _upsert_analyses(db, project_id, completed)
        _clear_pending(db, project_id)
        changed = db.execute(update(Review).where(
            Review.project_id == project_id, Review.id.in_(failed_ids)
        ).values(status="Pending analysis"))
        if changed.rowcount != len(failed_ids):
            raise ValueError("Invalid pending review set")
        db.add_all(PendingAnalysis(review_id=i, snapshot=snapshot) for i in failed_ids)


def _project_tasks(db, project_id):
    from .models import Task as Card, Cluster
    return db.scalars(select(Card).where(Card.project_id == project_id).options(
        selectinload(Card.cluster).selectinload(Cluster.sources),
        selectinload(Card.cluster).selectinload(Cluster.reviews)
    ).order_by(Card.id)).all()


def get_tasks(project_id=1):
    with get_session_local()() as db:
        return [Task.model_validate(t) for t in _project_tasks(db, project_id)]


def _upsert_tasks(db, project_id, tasks):
    from .models import Cluster, ClusterSource, Review, Task as Card
    existing = _project_tasks(db, project_id)
    saved = []
    for task in tasks:
        ids = set(task.review_ids)
        candidates = [c for c in existing if c.category == task.category and c.cluster_id]
        matches = [c for c in candidates if set(c.review_ids) == ids]
        if not matches:
            matches = [c for c in candidates if c.review_ids and set(c.review_ids) < ids]
        if len(matches) > 1:
            raise ClusterConflict("Multiple existing tasks match the generated cluster")
        if matches:
            card = matches[0]
        else:
            card = Card(project_id=project_id, status=task.status,
                        assignee_id=task.assignee_id, due_date=task.due_date)
            existing.append(card)
            db.add(card)
        card.title, card.description = task.title, task.description
        card.category, card.priority = task.category, task.priority
        if ids:
            reviews = db.scalars(select(Review).where(
                Review.project_id == project_id, Review.id.in_(ids))).all()
            if len(reviews) != len(task.review_ids):
                raise ClusterConflict("Unknown, duplicate or out-of-project review")
            if card.cluster is None:
                card.cluster = Cluster(project_id=project_id, title=task.title)
            card.cluster.title = task.title
            card.cluster.sources = [ClusterSource(review_id=i, position=j)
                                    for j, i in enumerate(task.review_ids)]
            for r in reviews:
                r.cluster = card.cluster
        db.flush()
        saved.append(Task.model_validate(card))
    return saved


def save_generated_tasks(tasks, project_id=1):
    with get_session_local().begin() as db:
        return _upsert_tasks(db, project_id, tasks)


def publish_analysis(analyses, tasks, project_id=1):
    with get_session_local().begin() as db:
        _upsert_analyses(db, project_id, analyses)
        saved = _upsert_tasks(db, project_id, tasks)
        _clear_pending(db, project_id)
        return saved
