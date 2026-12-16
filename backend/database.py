import os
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
    url = get_database_url()
    connect_args = {'check_same_thread': False} if url.startswith('sqlite') else {}
    return create_engine(url, connect_args=connect_args, future=True)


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
