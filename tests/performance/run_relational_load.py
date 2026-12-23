"""Run from the repository root with the backend interpreter. See tests/d4/README.md."""

import csv
import json
import os
import secrets
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.request import ProxyHandler, Request, build_opener

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(sys.argv[1]).resolve()
OUT.mkdir(parents=True, exist_ok=False)
LOCUST = os.environ.get("LOCUST_BIN", "locust")
os.environ.update(GEMINI_API_KEY="", GOOGLE_API_KEY="", PYTHON_DOTENV_DISABLED="1")
os.environ.pop("DATABASE_URL", None)
sys.path.insert(0, str(ROOT))


def run():
    from backend import database
    from backend.schemas import Task

    with socket.socket() as port_check:
        port_check.bind(("127.0.0.1", 18764))
    os.environ["REVIEWPULSE_DEMO_PASSWORD"] = secrets.token_hex(18) + "A1"
    database.init_db()
    cards = [
        Task(
            id=i + 1,
            title=f"Fixture {i + 1}",
            description="Local board read",
            category="Crash/Bug",
            priority="Moderate",
            review_ids=list(range(3 * i + 1, 3 * i + 4)),
        )
        for i in range(4)
    ]
    # Keep the same response workload, with real foreign keys on the SQLAlchemy build.
    from backend.seed import seed_demo_data

    with database.get_session_local()() as db:
        seed_demo_data(db)
    cards = database.save_generated_tasks(cards)
    assert [t.review_ids for t in cards] == [
        [1, 2, 3],
        [4, 5, 6],
        [7, 8, 9],
        [10, 11, 12],
    ]
    server = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "backend.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            "18764",
            "--no-access-log",
        ],
        cwd=ROOT,
    )
    try:
        url = "http://127.0.0.1:18764/api/projects/1/tasks"
        local = build_opener(ProxyHandler({}))
        login = Request(
            "http://127.0.0.1:18764/api/auth/login",
            data=json.dumps(
                {
                    "email": "pm@reviewpulse.local",
                    "password": os.environ["REVIEWPULSE_DEMO_PASSWORD"],
                }
            ).encode(),
            headers={"Content-Type": "application/json"},
        )
        for _ in range(100):
            if server.poll() is not None:
                raise RuntimeError("Test server exited")
            try:
                with local.open(login, timeout=5) as response:
                    token = json.load(response)["access_token"]
                os.environ["D4_LOCAL_TOKEN"] = token
                with local.open(
                    Request(url, headers={"Authorization": "Bearer " + token}),
                    timeout=5,
                ) as res:
                    assert json.load(res) == [t.model_dump() for t in cards]
                break
            except ConnectionError:
                time.sleep(0.1)
            except OSError as exc:
                if hasattr(exc, "code"):
                    raise
                time.sleep(0.1)
        else:
            raise TimeoutError("Board did not become ready")
        with (OUT / "summary.csv").open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow(
                [
                    "users",
                    "requests",
                    "failures",
                    "avg_ms",
                    "median_ms",
                    "p95_ms",
                    "requests_per_second",
                    "error_pct",
                ]
            )
            for users in (1, 10, 25, 50):
                prefix = str(OUT / f"users-{users}")
                args = [
                    LOCUST,
                    "-f",
                    "tests/performance/locustfile.py",
                    "--headless",
                    "--reset-stats",
                    "-u",
                    str(users),
                    "-r",
                    str(users),
                    "-t",
                    "20s",
                    "--csv",
                    prefix,
                    "--csv-full-history",
                    "--html",
                    prefix + ".html",
                    "--only-summary",
                ]
                with open(prefix + ".log", "w") as log:
                    proc = subprocess.run(
                        args, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT
                    )
                if proc.returncode not in (0, 1):
                    raise RuntimeError(f"Locust exit {proc.returncode}")
                with open(prefix + "_stats.csv") as source:
                    row = next(
                        r for r in csv.DictReader(source) if r["Name"] == "Aggregated"
                    )
                n, errors = int(row["Request Count"]), int(row["Failure Count"])
                assert n > 0 and (proc.returncode == 0 or errors > 0)
                with open(prefix + "_stats_history.csv") as source:
                    assert (
                        max(int(r["User Count"]) for r in csv.DictReader(source))
                        == users
                    )
                values = (
                    [users, n, errors]
                    + [
                        row[col]
                        for col in (
                            "Average Response Time",
                            "Median Response Time",
                            "95%",
                            "Requests/s",
                        )
                    ]
                    + [100 * errors / n]
                )
                w.writerow(values)
                f.flush()
                print(values, flush=True)
    finally:
        server.terminate()
        server.wait(timeout=15)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["REVIEWPULSE_DB"] = str(Path(tmp) / "board.db")
        run()
