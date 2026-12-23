from ..schemas import Review, Analysis, Task
from .evidence import has_evidence


MIN_CLUSTER_SIZE = 3


def calculate_priority(
    cluster_reviews: list[Review],
    cluster_analyses: list[Analysis]
) -> str:

    size = len(cluster_reviews)

    average_rating = sum(
        review.rating for review in cluster_reviews
    ) / size

    average_sentiment = sum(
        analysis.score for analysis in cluster_analyses
    ) / len(cluster_analyses)

    severity = 0

    # Cluster size
    if size >= 10:
        severity += 3
    elif size >= 5:
        severity += 2
    else:
        severity += 1

    # Average rating
    if average_rating <= 2:
        severity += 2
    elif average_rating <= 3:
        severity += 1

    # Sentiment score
    if average_sentiment <= -0.7:
        severity += 2
    elif average_sentiment <= -0.3:
        severity += 1

    # Final priority
    if severity >= 5:
        return "Critical"

    if severity >= 3:
        return "Moderate"

    return "Low"


def generate_tasks(
    reviews: list[Review],
    analyses: list[Analysis],
    clusters: list[list[int]]
) -> list[Task]:

    tasks = []

    review_map = {
        review.id: review
        for review in reviews
    }

    analysis_map = {
        analysis.review_id: analysis
        for analysis in analyses
    }

    for cluster in clusters:

        valid_ids = [
            review_id
            for review_id in dict.fromkeys(cluster)
            if review_id in review_map
            and review_id in analysis_map
            and has_evidence(analysis_map[review_id].root_cause)
        ]

        if len(valid_ids) < MIN_CLUSTER_SIZE:
            continue

        cluster_reviews = [
            review_map[review_id]
            for review_id in valid_ids
        ]

        cluster_analyses = [
            analysis_map[review_id]
            for review_id in valid_ids
        ]

        tasks.append(describe_card(len(tasks) + 1, cluster_reviews, cluster_analyses))

    return tasks


def describe_card(task_id, cluster_reviews, cluster_analyses):
    """Describe current evidence, also when an existing card falls below threshold."""
    valid_ids = [r.id for r in cluster_reviews]
    representative = cluster_analyses[0]

    category = representative.category
    root_cause = representative.root_cause

    priority = calculate_priority(
        cluster_reviews,
        cluster_analyses
    )

    if category == "Feature Request":
        title = f"Evaluate: {root_cause}"
    else:
        title = f"Investigate: {root_cause}"

    average_rating = sum(
        review.rating for review in cluster_reviews
    ) / len(cluster_reviews)

    description = (
        f"Category: {category}\n"
        f"Possible root cause: {root_cause}\n"
        f"Related reviews: {len(valid_ids)}\n"
        f"Average rating: {average_rating:.2f}/5\n"
        f"Review the linked user feedback "
        f"and implement an appropriate solution."
    )

    return Task(
        id=task_id,
        title=title[:200],
        description=description,
        category=category,
        priority=priority,
        status="To Do",
        review_ids=valid_ids
    )
