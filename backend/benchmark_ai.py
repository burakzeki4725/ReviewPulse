
import json
import time
import argparse

from pathlib import Path

from .schemas import Review
from .services.review_analyzer import analyze_reviews
from .services.clustering import cluster_reviews
from .services.task_generator import generate_tasks


DATA_PATH = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "sample_reviews.json"
)

TARGET_REVIEWS = 100
TARGET_SECONDS = 15


def load_reviews(count: int) -> list[Review]:

    with open(DATA_PATH, encoding="utf-8") as file:
        data = json.load(file)

    original_reviews = [
        Review.model_validate(item)
        for item in data
    ]

    if not original_reviews:
        raise ValueError("Sample dataset is empty")

    reviews = []

    for index in range(count):

        original = original_reviews[
            index % len(original_reviews)
        ]

        review = original.model_copy(
            update={"id": index + 1}
        )

        reviews.append(review)

    return reviews


def run_benchmark(count: int):

    reviews = load_reviews(count)

    print("\n=== REVIEWPULSE PERFORMANCE TEST ===")
    print(f"Total reviews: {len(reviews)}")

    total_start = time.perf_counter()

    # 1. AI analysis
    print("\nStarting AI analysis...")

    start = time.perf_counter()

    analyses = analyze_reviews(reviews)

    analysis_time = time.perf_counter() - start

    # 2. Clustering
    start = time.perf_counter()

    clusters = cluster_reviews(analyses)

    clustering_time = time.perf_counter() - start

    # 3. Task generation
    start = time.perf_counter()

    tasks = generate_tasks(
        reviews,
        analyses,
        clusters
    )

    task_time = time.perf_counter() - start

    total_time = time.perf_counter() - total_start

    throughput = len(analyses) / total_time

    # Verify completeness
    expected_ids = {
        review.id for review in reviews
    }

    actual_ids = {
        analysis.review_id
        for analysis in analyses
    }

    complete = (
        expected_ids == actual_ids
        and len(analyses) == len(reviews)
    )

    print("\n=== PERFORMANCE RESULTS ===")

    print(f"Total reviews: {len(reviews)}")
    print(f"Analyzed reviews: {len(analyses)}")
    print(f"Clusters: {len(clusters)}")
    print(f"Generated tasks: {len(tasks)}")

    print(
        f"\nAI analysis: "
        f"{analysis_time:.3f} seconds"
    )

    print(
        f"Clustering: "
        f"{clustering_time:.6f} seconds"
    )

    print(
        f"Task generation: "
        f"{task_time:.6f} seconds"
    )

    print(
        f"Total pipeline: "
        f"{total_time:.3f} seconds"
    )

    print(
        f"Throughput: "
        f"{throughput:.2f} reviews/second"
    )

    print("\n=== VALIDATION ===")

    print(
        "Analysis completeness:",
        "PASS" if complete else "FAIL"
    )

    if count == TARGET_REVIEWS:

        print("\n=== PERFORMANCE REQUIREMENT ===")

        print(
            f"Target: {TARGET_REVIEWS} reviews "
            f"in {TARGET_SECONDS} seconds"
        )

        print(
            f"Actual: {total_time:.3f} seconds"
        )

        if complete and total_time <= TARGET_SECONDS:

            print("Performance target: PASS")

        else:

            print("Performance target: FAIL")

    print("\n=== BENCHMARK COMPLETED ===")


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--count",
        type=int,
        default=20
    )

    args = parser.parse_args()

    if args.count <= 0:
        parser.error("--count must be positive")

    run_benchmark(args.count)
