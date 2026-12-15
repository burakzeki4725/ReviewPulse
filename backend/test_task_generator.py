from backend.schemas import Review, Analysis
from backend.services.task_generator import generate_tasks


reviews = []
analyses = []


def add_review(
    review_id, rating, category,
    sentiment, score, root_cause
):
    reviews.append(
        Review(
            id=review_id,
            rating=rating,
            text=root_cause,
            date="2026-12-10"
        )
    )

    analyses.append(
        Analysis(
            review_id=review_id,
            category=category,
            sentiment=sentiment,
            score=score,
            root_cause=root_cause
        )
    )


# Cluster 1: Critical
for i in range(1, 4):
    add_review(
        i, 1, "Crash/Bug",
        "Negative", -0.9,
        "Settings screen crash"
    )


# Cluster 2: Moderate
for i in range(4, 7):
    add_review(
        i, 3, "UX/UI",
        "Negative", -0.5,
        "Confusing navigation menu"
    )


# Cluster 3: Low
for i in range(7, 10):
    add_review(
        i, 5, "Feature Request",
        "Positive", 0.8,
        "Missing dark mode"
    )


# Cluster 4: Insufficient reviews
for i in range(10, 12):
    add_review(
        i, 1, "Crash/Bug",
        "Negative", -0.9,
        "Login authentication failure"
    )


clusters = [
    [1, 2, 3],
    [4, 5, 6],
    [7, 8, 9],
    [10, 11]
]


def test_task_generator():

    tasks = generate_tasks(
        reviews,
        analyses,
        clusters
    )

    print("Generated tasks:", len(tasks))

    for task in tasks:
        print("\n--------------------")
        print("Title:", task.title)
        print("Category:", task.category)
        print("Priority:", task.priority)
        print("Status:", task.status)
        print("Review IDs:", task.review_ids)

    assert len(tasks) == 3

    assert tasks[0].priority == "Critical"
    assert tasks[1].priority == "Moderate"
    assert tasks[2].priority == "Low"

    assert tasks[0].review_ids == [1, 2, 3]
    assert tasks[1].review_ids == [4, 5, 6]
    assert tasks[2].review_ids == [7, 8, 9]

    assert all(
        task.status == "To Do"
        for task in tasks
    )

    print("\nALL TESTS PASSED!")


if __name__ == "__main__":
    test_task_generator()