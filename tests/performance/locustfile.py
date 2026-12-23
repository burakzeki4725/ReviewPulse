"""Only exercise a private loopback instance seeded by run_load.py."""

import os

from locust import HttpUser, constant, task

HOST = "http://127.0.0.1:18764"


class BoardReader(HttpUser):
    host = HOST
    wait_time = constant(0.1)

    def on_start(self):
        if self.host != HOST:
            raise RuntimeError("This workload is limited to the local D4 fixture.")

        self.client.headers.update(
            {"Authorization": "Bearer " + os.environ["D4_LOCAL_TOKEN"]}
        )

    @task
    def list_tasks(self):
        with self.client.get(
            "/api/projects/1/tasks",
            catch_response=True,
            timeout=5,
            allow_redirects=False,
        ) as response:
            if response.status_code != 200:
                response.failure(f"Expected 200, got {response.status_code}")
                return
            try:
                rows = response.json()
                if [r["id"] for r in rows] != [1, 2, 3, 4] or any(
                    r["status"] != "To Do"
                    or r["review_ids"] != list(range(3 * i + 1, 3 * i + 4))
                    for i, r in enumerate(rows)
                ):
                    response.failure("Unexpected board contents")
            except (ValueError, TypeError, KeyError):
                response.failure("Invalid task list")
