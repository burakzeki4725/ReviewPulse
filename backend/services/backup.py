"""Create consistent database snapshots and restore only into a fresh target."""

import argparse
import logging
import os
import sqlite3
import subprocess
from contextlib import closing
from datetime import datetime, timezone
from functools import partial
from pathlib import Path
from tempfile import TemporaryDirectory

from sqlalchemy.engine import make_url

from .. import database
from ..locks import ProjectBusy, project_lock

LOG = logging.getLogger(__name__)


def _postgres(command, url, *args):
    env = dict(os.environ, PGDATABASE=url.database)
    for key, value in {
        "PGHOST": url.host,
        "PGPORT": url.port,
        "PGUSER": url.username,
        "PGPASSWORD": url.password,
    }.items():
        if value is not None:
            env[key] = str(value)
    for key in ("sslmode", "sslrootcert", "sslcert", "sslkey", "connect_timeout"):
        if key in url.query:
            env["PG" + key.upper()] = str(url.query[key])
    result = subprocess.run(
        [command, *args], env=env, capture_output=True, timeout=1500, check=False
    )
    if result.returncode:
        raise RuntimeError(
            f"{command} failed; check PostgreSQL connectivity and database permissions"
        )


def _sqlite_copy(source, target):
    with closing(
        sqlite3.connect(source.resolve().as_uri() + "?mode=ro", uri=True)
    ) as src:
        with closing(sqlite3.connect(target)) as dst:
            src.backup(dst)
            if dst.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
                raise RuntimeError("SQLite snapshot failed its integrity check")


def _atomic_copy(destination, write):
    with TemporaryDirectory(dir=destination.parent, prefix=".snapshot-") as directory:
        # Closed before use: Windows refuses to open a temporary file a second time.
        staging = Path(directory) / "snapshot"
        staging.touch(mode=0o600)
        write(staging)
        with staging.open("r+b") as handle:
            os.fsync(handle.fileno())
        # Linking creates the destination in one step and refuses to overwrite it.
        os.link(staging, destination)


def create_backup(directory, *, day=None):
    url = database.get_engine().url
    destination = Path(directory).resolve()
    destination.mkdir(mode=0o700, parents=True, exist_ok=True)
    day = day or datetime.now(timezone.utc).date().isoformat()
    if url.get_backend_name() == "postgresql":
        output = destination / f"reviewpulse-{day}.dump"
        write = partial(_postgres, "pg_dump", url, "--format=custom", "--file")
    elif url.database not in ("", None, ":memory:"):
        output = destination / f"reviewpulse-{day}.sqlite3"
        write = partial(_sqlite_copy, Path(url.database))
    else:
        raise RuntimeError("Daily backups require a persistent database")
    if not output.exists():
        _atomic_copy(output, write)
    return output


def daily_backup():
    directory = os.getenv("REVIEWPULSE_BACKUP_DIR")
    if not directory:
        url = database.get_engine().url
        if url.get_backend_name() != "sqlite" or url.database in (None, "", ":memory:"):
            return
        directory = Path(url.database).resolve().parent / "backups"
    try:
        with project_lock(-1):
            create_backup(directory)
    except ProjectBusy:
        return
    except Exception:
        LOG.error(
            "Daily database backup failed. Check backup storage and connectivity."
        )


def restore(snapshot, target):
    snapshot = Path(snapshot).resolve(strict=True)
    if snapshot.suffix == ".dump":
        url = make_url(target)
        if (
            url.get_backend_name() != "postgresql"
            or url.database == database.get_engine().url.database
        ):
            raise ValueError(
                "Provide a fresh PostgreSQL database with a separate database name"
            )
        _postgres(
            "pg_restore",
            url,
            "--dbname",
            url.database,
            "--single-transaction",
            "--exit-on-error",
            "--no-owner",
            "--no-acl",
            str(snapshot),
        )
    else:
        _atomic_copy(Path(target).resolve(), partial(_sqlite_copy, snapshot))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    backup = commands.add_parser("backup")
    backup.add_argument("directory")
    recover = commands.add_parser("restore")
    recover.add_argument("snapshot")
    recover.add_argument("target")
    args = parser.parse_args()
    if args.command == "backup":
        with project_lock(-1, wait=True):
            print(create_backup(args.directory))
    else:
        restore(args.snapshot, args.target)


if __name__ == "__main__":
    main()
