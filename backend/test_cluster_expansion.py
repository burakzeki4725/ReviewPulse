from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from . import database
from .schemas import Task


def test_cluster_expansion():

    with TemporaryDirectory() as temp_dir:

        test_db = Path(temp_dir) / "test_expansion.db"

        with patch.object(database, "DB", test_db):

            database.init_db()

            # Create the original task
            original_task = Task(
                id=1,
                title="Investigate settings crash",
                description="Three users reported a crash.",
                category="Crash/Bug",
                priority="Moderate",
                status="In Progress",
                review_ids=[1, 2, 3],
                assignee_id=7,
                due_date="2026-12-20"
            )

            first_result = database.save_generated_tasks(
                [original_task]
            )

            original_id = first_result[0].id

            print("TEST 1 PASSED: Original task created")

            # Simulate two additional reviews
            expanded_task = Task(
                id=1,
                title="Investigate settings crash",
                description="Five users reported a crash.",
                category="Crash/Bug",
                priority="Critical",
                status="To Do",
                review_ids=[1, 2, 3, 4, 5]
            )

            second_result = database.save_generated_tasks(
                [expanded_task]
            )

            updated_task = second_result[0]

            # Check task identity
            assert updated_task.id == original_id

            print("TEST 2 PASSED: Original task ID preserved")

            # Check expanded review cluster
            assert set(updated_task.review_ids) == {
                1, 2, 3, 4, 5
            }

            print("TEST 3 PASSED: Review cluster expanded")

            # Check status
            assert updated_task.status == "In Progress"

            print("TEST 4 PASSED: Task status preserved")

            # Check priority
            assert updated_task.priority == "Critical"

            print("TEST 5 PASSED: Priority updated")

            # Check assignment
            assert updated_task.assignee_id == 7

            print("TEST 6 PASSED: Assignee preserved")

            # Check due date
            assert updated_task.due_date == "2026-12-20"

            print("TEST 7 PASSED: Due date preserved")

            # Check database records
            with database.connection() as db:

                count = db.execute(
                    "SELECT COUNT(*) FROM demo_tasks"
                ).fetchone()[0]

                row = db.execute(
                    "SELECT payload FROM demo_tasks"
                ).fetchone()

                persisted_task = Task.model_validate_json(
                    row["payload"]
                )

            assert count == 1
            assert persisted_task == updated_task

            print("TEST 8 PASSED: No duplicate task created")

            print("\nALL CLUSTER EXPANSION TESTS PASSED!")


if __name__ == "__main__":
    test_cluster_expansion()