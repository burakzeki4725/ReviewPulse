import os
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from typing import Generator

from sqlalchemy import create_engine, delete, event, select, update
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, selectinload, sessionmaker
from sqlalchemy.pool import NullPool

from .schemas import Analysis, Task

# Default SQLite path (also monkeypatched in tests via database.DB)
DB = Path(os.getenv("REVIEWPULSE_DB", str(Path(__file__).with_name("reviewpulse.db"))))


class Base(DeclarativeBase):
    pass


@event.listens_for(Engine, "connect")
def _set_sqlite_pragma(dbapi_connection, connection_record):
    """Ensure SQLite enforces ON DELETE CASCADE / SET NULL foreign key rules."""
    module_name = getattr(type(dbapi_connection), "__module__", "")
    if "sqlite3" in module_name:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


def get_database_url() -> str:
    """Use DATABASE_URL (e.g. PostgreSQL in production) or local SQLite DB path."""
    env_url = os.getenv("DATABASE_URL")
    if env_url:
        if env_url.startswith(("postgres://", "postgresql://")):
            return "postgresql+psycopg://" + env_url.split("://", 1)[1]
        return env_url
    return f"sqlite:///{Path(DB).as_posix()}"


def get_engine() -> Engine:
    return _engine(get_database_url())


@lru_cache(maxsize=8)
def _engine(url):
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    return create_engine(
        url,
        connect_args=connect_args,
        future=True,
        **(
            {"poolclass": NullPool}
            if url.startswith("sqlite:///") and not url.endswith(":memory:")
            else {}
        ),
    )


def get_session_local():
    from .locks import locked_connection

    connection = locked_connection.get()
    if connection is not None and connection.invalidated:
        raise RuntimeError("Database connection holding the project lock was lost")
    bind = connection if connection is not None else get_engine()
    return sessionmaker(bind=bind, autoflush=False, expire_on_commit=False)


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
    with get_session_local()() as db:
        return project_analyses(db, project_id)


def project_analyses(db, project_id, *, current_only=False):
    from .models import AnalysisResult, Review

    query = select(AnalysisResult).join(Review).where(Review.project_id == project_id)
    if current_only:
        query = query.where(Review.status == "Analysed")
    rows = db.scalars(query.order_by(AnalysisResult.review_id))
    return [Analysis.model_validate(r).model_copy(update={"id": None}) for r in rows]


def ai_inputs(db, project_id):
    """Read raw evidence only on the server and project it for model use."""
    from .models import AnalysisVersion, Review, ReviewMask
    from .services.privacy import StaleMask, model_input

    rows = db.execute(
        select(Review, ReviewMask, AnalysisVersion.digest)
        .outerjoin(ReviewMask, ReviewMask.review_id == Review.id)
        .outerjoin(AnalysisVersion, AnalysisVersion.review_id == Review.id)
        .where(Review.project_id == project_id)
        .order_by(Review.id)
    )
    inputs, versions = [], {}
    for review, mask, version in rows:
        try:
            inputs.append(model_input(review, mask))
        except StaleMask as exc:
            raise ClusterConflict(str(exc)) from None
        versions[review.id] = version
    return inputs, versions


def _check_inputs(db, project_id, expected):
    if expected is None:
        return
    from .services.privacy import fingerprint

    inputs, _ = ai_inputs(db, project_id)
    current = {r.id: fingerprint(r) for r in inputs}
    # An append belongs to the next tick. An edit/deletion invalidates this result.
    if any(current.get(i) != digest for i, digest in expected.items()):
        raise ClusterConflict(
            "Review inputs changed during analysis. Retry the project."
        )


def _upsert_analyses(db, project_id, analyses):
    from .models import AnalysisResult, AnalysisVersion, Review, ReviewMask
    from .services.privacy import fingerprint, model_input

    if not analyses:
        return
    reviews = {
        r.id: r
        for r in db.scalars(
            select(Review)
            .where(
                Review.project_id == project_id,
                Review.id.in_([a.review_id for a in analyses]),
            )
            .options(selectinload(Review.analysis))
        )
    }
    versions = {
        v.review_id: v
        for v in db.scalars(
            select(AnalysisVersion).where(AnalysisVersion.review_id.in_(reviews))
        )
    }
    masks = {
        m.review_id: m
        for m in db.scalars(select(ReviewMask).where(ReviewMask.review_id.in_(reviews)))
    }
    for a in analyses:
        review = reviews[a.review_id]
        version = versions.get(review.id)
        if version is None:
            version = AnalysisVersion(review_id=review.id)
            db.add(version)
        version.digest = fingerprint(model_input(review, masks.get(review.id)))
        if review.analysis is None:
            review.analysis = AnalysisResult(review_id=review.id)
        if not review.analysis.user_edited:
            review.analysis.category = a.category
        for key in ("sentiment", "score", "root_cause"):
            setattr(review.analysis, key, getattr(a, key))
        review.status = "Analysed"


def save_analyses(analyses, project_id=1):
    with get_session_local().begin() as db:
        _upsert_analyses(db, project_id, analyses)


def get_pending_rows(project_id=1):
    from .models import PendingAnalysis as Queue
    from .models import Review

    with get_session_local()() as db:
        return (
            db.execute(
                select(Queue.review_id, Queue.snapshot)
                .join(Review)
                .where(Review.project_id == project_id)
                .order_by(Queue.review_id)
            )
            .mappings()
            .all()
        )


def _clear_pending(db, project_id, expected=None):
    from .models import PendingAnalysis as Queue
    from .models import Review

    ids = select(Review.id).where(Review.project_id == project_id)
    if expected is not None:
        ids = ids.where(Review.id.in_(expected))
    db.execute(delete(Queue).where(Queue.review_id.in_(ids)))


def record_incomplete(completed, failed_ids, snapshot, project_id=1, *, expected=None):
    from .models import PendingAnalysis, Review

    with get_session_local().begin() as db:
        _check_inputs(db, project_id, expected)
        _upsert_analyses(db, project_id, completed)
        _clear_pending(db, project_id, expected)
        changed = db.execute(
            update(Review)
            .where(Review.project_id == project_id, Review.id.in_(failed_ids))
            .values(status="Pending analysis")
        )
        if changed.rowcount != len(failed_ids):
            raise ValueError("Invalid pending review set")
        db.add_all(PendingAnalysis(review_id=i, snapshot=snapshot) for i in failed_ids)


def _project_tasks(db, project_id):
    from .models import Cluster
    from .models import Task as Card

    return db.scalars(
        select(Card)
        .where(Card.project_id == project_id)
        .options(
            selectinload(Card.cluster).selectinload(Cluster.sources),
            selectinload(Card.cluster).selectinload(Cluster.reviews),
        )
        .order_by(Card.id)
    ).all()


def get_tasks(project_id=1):
    with get_session_local()() as db:
        return [Task.model_validate(t) for t in _project_tasks(db, project_id)]


def task_signature(category, review_ids):
    evidence = ",".join(str(i) for i in sorted(review_ids))
    return sha256(f"{category}:{evidence}".encode()).hexdigest()


def _upsert_tasks(db, project_id, tasks, *, reconcile=False):
    from .models import Cluster, ClusterSource, DismissedTask, GeneratedTask, Review
    from .models import Task as Card

    existing = _project_tasks(db, project_id)
    managed = (
        set(
            db.scalars(
                select(GeneratedTask.task_id)
                .join(Card)
                .where(Card.project_id == project_id)
            )
        )
        if reconcile
        else set()
    )
    dismissed = (
        set(
            db.scalars(
                select(DismissedTask.signature).where(
                    DismissedTask.project_id == project_id
                )
            )
        )
        if reconcile
        else set()
    )
    saved = []
    claimed = set()
    for task in tasks:
        ids = set(task.review_ids)
        if dismissed and task_signature(task.category, ids) in dismissed:
            continue
        candidates = [
            c
            for c in existing
            if c.category == task.category
            and c.cluster_id
            and not (c.customization and c.customization.manual)
        ]
        matches = [c for c in candidates if set(c.review_ids) == ids]
        if not matches:
            matches = [
                c for c in candidates if c.review_ids and set(c.review_ids) < ids
            ]
        if reconcile and not matches:
            # A correction or changed source may shrink or reclassify a cluster.
            # Reuse an unambiguous card instead of publishing a duplicate.
            matches = [
                c
                for c in existing
                if c.id in managed
                and c.cluster_id
                and (
                    ids <= set(c.review_ids)
                    or 2 * len(ids.intersection(c.review_ids))
                    > max(len(ids), len(c.review_ids))
                )
            ]
        if len(matches) > 1:
            raise ClusterConflict("Multiple existing tasks match the generated cluster")
        created = not matches
        if matches:
            card = matches[0]
            if card.id in claimed:
                raise ClusterConflict("Existing task would split across clusters")
        else:
            card = Card(
                project_id=project_id,
                status=task.status,
                assignee_id=task.assignee_id,
                due_date=task.due_date,
            )
            existing.append(card)
            db.add(card)
        card.title, card.description = task.title, task.description
        card.category, card.priority = task.category, task.priority
        if ids:
            reviews = db.scalars(
                select(Review).where(
                    Review.project_id == project_id, Review.id.in_(ids)
                )
            ).all()
            if len(reviews) != len(task.review_ids):
                raise ClusterConflict("Unknown, duplicate or out-of-project review")
            if card.cluster is None:
                card.cluster = Cluster(project_id=project_id, title=task.title)
            card.cluster.title = task.title
            if reconcile:
                for old in list(card.cluster.reviews):
                    if old.id not in ids:
                        old.cluster = None
            card.cluster.sources = [
                ClusterSource(review_id=i, position=j)
                for j, i in enumerate(task.review_ids)
            ]
            for r in reviews:
                r.cluster = card.cluster
        db.flush()
        if created and reconcile:
            db.add(GeneratedTask(task_id=card.id))
        claimed.add(card.id)
        saved.append(Task.model_validate(card))
    inactive = managed - claimed
    for card in existing:
        if card.id in inactive:
            _refresh_remaining_sources(db, card)
    return saved


def _refresh_remaining_sources(db, card):
    """Keep the card and workflow if corrections leave fewer than three sources."""
    from .models import Review
    from .services.clustering import is_actionable
    from .services.task_generator import describe_card

    if not card.cluster or not card.review_ids:
        return
    rows = {
        r.id: r
        for r in db.scalars(
            select(Review)
            .where(Review.project_id == card.project_id, Review.id.in_(card.review_ids))
            .options(selectinload(Review.analysis))
        )
    }
    remaining = [
        rows[i]
        for i in card.review_ids
        if i in rows
        and rows[i].cluster_id == card.cluster_id
        and rows[i].analysis
        and rows[i].analysis.category == card.category
        and is_actionable(rows[i].analysis)
    ]
    if not remaining:
        # Historical evidence remains traceable even after the last source moves.
        card.description = (
            "Historical task. No current matching sources. Original evidence retained."
        )
        for row in list(card.cluster.reviews):
            row.cluster = None
        return
    summary = describe_card(card.id, remaining, [r.analysis for r in remaining])
    card.title = card.cluster.title = summary.title
    card.description, card.priority = summary.description, summary.priority
    for row in list(card.cluster.reviews):
        if row not in remaining:
            row.cluster = None
    card.cluster.sources = [
        link for link in card.cluster.sources if link.review_id in summary.review_ids
    ]


def save_generated_tasks(tasks, project_id=1):
    with get_session_local().begin() as db:
        return _upsert_tasks(db, project_id, tasks)


def reconcile_tasks(db, project_id, tasks):
    db.flush()
    return _upsert_tasks(db, project_id, tasks, reconcile=True)


def publish_analysis(analyses, tasks, project_id=1, *, expected=None):
    with get_session_local().begin() as db:
        _check_inputs(db, project_id, expected)
        _upsert_analyses(db, project_id, analyses)
        saved = reconcile_tasks(db, project_id, tasks)
        _clear_pending(db, project_id, expected)
        return saved
