from backend.schemas import Analysis
from backend.services.clustering import cluster_reviews

analyses = [
    Analysis(
        review_id=1,
        category="Crash/Bug",
        sentiment="Negative",
        score=-0.9,
        root_cause="Settings screen crash",
    ),
    Analysis(
        review_id=2,
        category="Crash/Bug",
        sentiment="Negative",
        score=-0.8,
        root_cause="Settings initialization crash",
    ),
    Analysis(
        review_id=3,
        category="Billing/Subscription",
        sentiment="Negative",
        score=-0.7,
        root_cause="Duplicate subscription payment",
    ),
    Analysis(
        review_id=4,
        category="Billing/Subscription",
        sentiment="Negative",
        score=-0.9,
        root_cause="Double subscription payment",
    ),
    Analysis(
        review_id=5,
        category="Feature Request",
        sentiment="Positive",
        score=0.6,
        root_cause="Missing dark mode",
    ),
    Analysis(
        review_id=6,
        category="Other",
        sentiment="Positive",
        score=0.9,
        root_cause="No issue reported",
    ),
    Analysis(
        review_id=7,
        category="Crash/Bug",
        sentiment="Negative",
        score=-0.8,
        root_cause="Login authentication failure",
    ),
]


def test_clustering():
    clusters = cluster_reviews(analyses)

    expected = [[1, 2], [3, 4], [5], [7]]

    print("Clustering results:")
    print(clusters)

    print("\nExpected results:")
    print(expected)

    assert clusters == expected, "Clustering test failed"

    print("\nTEST PASSED!")


if __name__ == "__main__":
    test_clustering()
