from backend.tests.fixtures_d4 import prepare_board
from unittest.mock import Mock

import pytest

from backend import database
from backend.schemas import Analysis, Review, Task
from backend.services import clustering, pipeline, review_analyzer
from backend.services.task_generator import calculate_priority
from backend.test_pipeline import reviews


def test_empty_input_skips_provider():
    assert review_analyzer.analyze_reviews([]) == []
    assert pipeline.run_pipeline([])["total_tasks"] == 0


def test_five_review_pipeline(monkeypatch):
    def classify(items):
        assert [r.id for r in items] == [1, 2, 3, 4, 5]
        cases = [
            ("Crash/Bug", "Negative", -0.9, "Crash on opening settings")
        ] * 3 + [
            ("Feature Request", "Neutral", 0, "Dark mode requested"),
            ("Other", "Positive", 1, "No issue reported"),
        ]
        return [
            Analysis(
                review_id=r.id,
                category=c,
                sentiment=s,
                score=n,
                root_cause=cause,
            )
            for r, (c, s, n, cause) in zip(items, cases)
        ]

    monkeypatch.setattr(pipeline, "analyze_reviews", classify)
    similar = Mock(wraps=clustering.cosine_similarity)
    monkeypatch.setattr(clustering, "cosine_similarity", similar)
    result = pipeline.run_pipeline(reviews)
    assert result["total_analyses"] == 5
    assert result["clusters"] == [[1, 2, 3], [4]]
    assert result["total_tasks"] == 1
    assert result["tasks"][0].review_ids == [1, 2, 3]
    assert similar.call_count == 1
    pipeline.run_pipeline(reviews)
    assert similar.call_count == 2


def test_clustering_neutral_issue_and_empty_vectors():
    assert clustering.cosine_similarity("the app", "a") == 0
    item = Analysis(
        review_id=1,
        category="UX/UI",
        sentiment="Neutral",
        score=0,
        root_cause="Small text",
    )
    assert clustering.is_actionable(item)
    assert not clustering.is_actionable(
        item.model_copy(update={"category": "Other"})
    )


@pytest.mark.parametrize(
    ("count", "priority"),
    [(4, "Moderate"), (5, "Moderate"), (9, "Moderate"), (10, "Critical")],
)
def test_priority_at_size_boundaries(count, priority):
    item = Review(id=1, rating=3, text="Slow sync", date="2026-12-01")
    analysis = Analysis(
        review_id=1,
        category="Crash/Bug",
        sentiment="Negative",
        score=-0.5,
        root_cause="Slow sync",
    )
    assert calculate_priority([item] * count, [analysis] * count) == priority


def test_ambiguous_cluster_expansion_rolls_back():
    prepare_board()

    def task(ids):
        return Task(
            id=1,
            category="Crash/Bug",
            priority="Critical",
            title="Check sync",
            review_ids=ids,
        )

    database.save_generated_tasks([task([1, 2, 3]), task([4, 5, 6])])
    with pytest.raises(ValueError, match="Multiple existing"):
        database.save_generated_tasks(
            [task([7, 8, 9]), task([1, 2, 3, 4, 5, 6])]
        )
    assert [t.review_ids for t in database.get_tasks()] == [[1, 2, 3], [4, 5, 6]]
