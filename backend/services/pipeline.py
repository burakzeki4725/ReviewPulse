from ..schemas import Analysis, Review
from .clustering import cluster_reviews
from .profiling import stage
from .review_analyzer import analyze_reviews
from .task_generator import generate_tasks


def run_pipeline(reviews: list[Review]) -> dict:

    if not reviews:
        return {
            "total_reviews": 0,
            "total_analyses": 0,
            "total_clusters": 0,
            "total_tasks": 0,
            "analyses": [],
            "clusters": [],
            "tasks": [],
        }

    # Step 1: Analyze reviews using Gemini
    with stage("analysis_ms"):
        analyses = analyze_reviews(reviews)

    return build_results(reviews, analyses)


def build_results(reviews: list[Review], analyses: list[Analysis]) -> dict:
    """Regenerate clusters and tasks from a complete set of analyses."""
    # Step 2: Group similar reviews
    with stage("clustering_ms"):
        clusters = cluster_reviews(analyses)

    # Step 3: Generate developer tasks
    with stage("task_generation_ms"):
        tasks = generate_tasks(reviews, analyses, clusters)

    # Step 4: Return pipeline results
    return {
        "total_reviews": len(reviews),
        "total_analyses": len(analyses),
        "total_clusters": len(clusters),
        "total_tasks": len(tasks),
        "analyses": analyses,
        "clusters": clusters,
        "tasks": tasks,
    }
