"""Project locks shared by workers using the same database."""

import errno
import sys
import time
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path
from threading import Lock

from sqlalchemy import text

from . import database


class ProjectBusy(Exception):
    pass


# PostgreSQL session locks must stay on the same connection as the writes they guard.
locked_connection = ContextVar("locked_connection", default=None)
_memory_lock = Lock()


# Both variants lock per open file, so they also exclude other threads in this process,
# and the operating system releases them if the process dies.
if sys.platform == "win32":
    import msvcrt

    def _lock_file(handle, wait):
        while True:
            handle.seek(0)
            try:
                return msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            except OSError as error:
                if error.errno not in (errno.EACCES, errno.EDEADLK):
                    raise
            if not wait:
                raise ProjectBusy
            # LK_LOCK gives up after ten seconds; poll so waiting has no limit, as with flock.
            time.sleep(0.05)

    def _unlock_file(handle):
        handle.seek(0)
        msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
else:
    import fcntl

    def _lock_file(handle, wait):
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | (0 if wait else fcntl.LOCK_NB))
        except BlockingIOError:
            raise ProjectBusy from None

    def _unlock_file(handle):
        fcntl.flock(handle, fcntl.LOCK_UN)


@contextmanager
def project_lock(key: int, *, wait: bool = False, namespace: int = 1358046):
    engine = database.get_engine()
    if engine.dialect.name == "postgresql":
        with engine.connect() as connection:
            statement = "pg_advisory_lock" if wait else "pg_try_advisory_lock"
            acquired = connection.scalar(
                text(f"SELECT {statement}(:namespace, :key)"),
                {"namespace": namespace, "key": key},
            )
            connection.commit()
            if not wait and not acquired:
                raise ProjectBusy
            token = locked_connection.set(connection)
            try:
                yield
            finally:
                locked_connection.reset(token)
                # Closing an invalidated connection has already released its lock.
                if not connection.invalidated:
                    connection.rollback()
                    try:
                        connection.execute(
                            text("SELECT pg_advisory_unlock(:namespace, :key)"),
                            {"namespace": namespace, "key": key},
                        )
                        connection.commit()
                    except BaseException:
                        connection.invalidate()
                        raise
    elif engine.dialect.name == "sqlite":
        filename = engine.url.database
        if filename in (None, "", ":memory:"):
            if not _memory_lock.acquire(blocking=wait):
                raise ProjectBusy
            try:
                yield
            finally:
                _memory_lock.release()
            return

        path = Path(filename).resolve()
        lock_dir = path.with_name(path.name + ".locks")
        lock_dir.mkdir(mode=0o700, exist_ok=True)
        # Keep the lock inode in place even when the process holding it exits.
        with (lock_dir / f"{namespace}-{key}").open("a") as handle:
            _lock_file(handle, wait)
            try:
                yield
            finally:
                _unlock_file(handle)
    else:
        raise RuntimeError("ReviewPulse requires PostgreSQL or SQLite")
