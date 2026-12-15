import tempfile
from pathlib import Path

from backend import database
from backend.schemas import Analysis, Task


def test_database():

    original_db = database.DB

    with tempfile.TemporaryDirectory() as temp_dir:

        database.DB = Path(temp_dir) / "test.db"

        try:

            # Test 1: Initialize database
            database.init_db()

            print("TEST 1 PASSED: Database initialized")

            # Test 2: Save review analysis
            analysis = Analysis(
                review_id=1,
                category="Crash/Bug",
                sentiment="Negative",
                score=-0.9,
                root_cause="Settings screen crash"
            )

            database.save_analyses([analysis])

            saved_analyses = database.get_saved_analyses()

            assert len(saved_analyses) == 1
            assert saved_analyses[0].review_id == 1
            assert saved_analyses[0].category == "Crash/Bug"

            print("TEST 2 PASSED: Analysis saved")

            # Test 3: Update existing analysis
            updated_analysis = analysis.model_copy(
                update={"score": -0.8}
            )

            database.save_analyses([updated_analysis])

            saved_analyses = database.get_saved_analyses()

            assert len(saved_analyses) == 1
            assert saved_analyses[0].score == -0.8

            print("TEST 3 PASSED: Analysis updated")

            # Test 4: Save generated task
            task = Task(
                id=1,
                title="Investigate settings crash",
                description="Fix the settings screen crash",
                category="Crash/Bug",
                priority="Critical",
                status="To Do",
                review_ids=[1, 2, 3]
            )

            saved_tasks = database.save_generated_tasks(
                [task]
            )

            assert len(saved_tasks) == 1
            assert saved_tasks[0].id == 1

            print("TEST 4 PASSED: Task saved")

            # Test 5: Prevent duplicate tasks
            database.save_generated_tasks([task])

            with database.connection() as db:

                count = db.execute(
                    "SELECT COUNT(*) FROM demo_tasks"
                ).fetchone()[0]

            assert count == 1

            print("TEST 5 PASSED: Duplicate prevented")

            # Test 6: Prevent ID conflicts
            second_task = Task(
                id=1,
                title="Add dark mode",
                description="Evaluate dark mode request",
                category="Feature Request",
                priority="Low",
                status="To Do",
                review_ids=[4, 5, 6]
            )

            saved_tasks = database.save_generated_tasks(
                [second_task]
            )

            assert saved_tasks[0].id == 2

            print("TEST 6 PASSED: Unique task ID assigned")

            # Test 7: Preserve task status
            with database.connection() as db:

                row = db.execute(
                    "SELECT payload FROM demo_tasks WHERE id=1"
                ).fetchone()

                existing_task = Task.model_validate_json(
                    row["payload"]
                )

                existing_task.status = "In Progress"

                db.execute(
                    "UPDATE demo_tasks SET payload=? WHERE id=1",
                    (existing_task.model_dump_json(),)
                )

            saved_tasks = database.save_generated_tasks(
                [task]
            )

            assert saved_tasks[0].status == "In Progress"

            print("TEST 7 PASSED: Task status preserved")

            print("\nALL DATABASE TESTS PASSED!")

        finally:

            database.DB = original_db


if __name__ == "__main__":
    test_database()