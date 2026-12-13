import sqlite3
import os
from pathlib import Path
from contextlib import contextmanager
DB = Path(os.getenv('REVIEWPULSE_DB', str(Path(__file__).with_name('reviewpulse.db'))))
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
        db.execute('CREATE TABLE IF NOT EXISTS demo_tasks (id INTEGER PRIMARY KEY, payload TEXT NOT NULL)')
