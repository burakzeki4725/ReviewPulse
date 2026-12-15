import json

from backend.schemas import Review
from backend.services.pipeline import run_pipeline


reviews = [
    Review(
        id=1,
        rating=1,
        text="The app crashes every time I open settings.",
        date="2026-12-10"
    ),
    Review(
        id=2,
        rating=1,
        text="Opening the settings screen causes the app to crash.",
        date="2026-12-10"
    ),
    Review(
        id=3,
        rating=2,
        text="The settings page crashes whenever I try to open it.",
        date="2026-12-10"
    ),
    Review(
        id=4,
        rating=4,
        text="Please add dark mode to the application.",
        date="2026-12-10"
    ),
    Review(
        id=5,
        rating=5,
        text="Great application. Everything works perfectly.",
        date="2026-12-10"
    )
]


def run_live_pipeline_check():

    print("Starting AI pipeline...\n")

    result = run_pipeline(reviews)

    print("Total reviews:", result["total_reviews"])
    print("Total analyses:", result["total_analyses"])
    print("Total clusters:", result["total_clusters"])
    print("Total tasks:", result["total_tasks"])

    print("\n--- ANALYSES ---")

    for analysis in result["analyses"]:
        print(
            json.dumps(
                analysis.model_dump(),
                indent=2
            )
        )

    print("\n--- CLUSTERS ---")
    print(result["clusters"])

    print("\n--- GENERATED TASKS ---")

    for task in result["tasks"]:
        print(
            json.dumps(
                task.model_dump(),
                indent=2
            )
        )

    assert result["total_reviews"] == 5
    assert result["total_analyses"] == 5

    assert any(
        set(task.review_ids) == {1, 2, 3}
        for task in result["tasks"]
    ), "Expected settings crash task was not generated"

    print("\nPIPELINE TEST PASSED!")


if __name__ == "__main__":
    run_live_pipeline_check()
