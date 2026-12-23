"""D4 component examples. The offline fixture blocks the provider and isolates SQLite."""

import json
from unittest.mock import Mock, call

import pytest

from backend.schemas import Analysis, Review
from backend.services import review_analyzer as ai
from backend.services.clustering import cluster_reviews
from backend.services.task_generator import generate_tasks


def review(i):
    return Review(id=i, text="Sync freezes", rating=1, date="2026-12-16")


def issue(i, category="Crash/Bug", cause="Sync freezes"):
    return Analysis(
        review_id=i,
        category=category,
        sentiment="Negative",
        score=-0.9,
        root_cause=cause,
    )


def test_u01_batch_failure_preserves_other_results(monkeypatch):
    # Arrange
    def batch(key, number, rows):
        if number == 2:
            raise TimeoutError()
        return [issue(r.id) for r in rows]

    monkeypatch.setattr(ai, "BATCH_SIZE", 2)
    monkeypatch.setattr(ai, "process_batch", batch)
    rows = [review(i) for i in (9, 2, 8, 4, 7)]
    # Act
    with pytest.raises(ai.IncompleteAnalysis) as caught:
        ai.analyze_reviews(rows)
    # Assert
    assert caught.value.failed_ids == [8, 4]
    assert [a.review_id for a in caught.value.completed] == [9, 2, 7]


def test_u02_parse_reorders_exact_ids():
    # Arrange
    raw = json.dumps([issue(2).model_dump(), issue(1).model_dump()])
    # Act
    result = ai.parse_response(raw, [review(1), review(2)])
    # Assert
    assert result == [issue(1), issue(2)]


@pytest.mark.parametrize("bad_id", [True, "1", 1.0, 99])
def test_u02_rejects_ambiguous_ids(bad_id):
    # Arrange
    row = dict(issue(1).model_dump(), review_id=bad_id)
    # Act and assert
    with pytest.raises(ValueError, match="Unexpected review ID"):
        ai.parse_response(json.dumps([row]), [review(1)])


def test_u03_masks_exact_alias_without_damaging_version():
    # Arrange
    text = "Fox fox @fox Foxglove v1.2.3 a@example.org"
    # Act
    safe = ai.redact_personal_info(text, "@Fox")
    # Assert
    assert safe == "[NICKNAME] [NICKNAME] [NICKNAME] Foxglove v1.2.3 [EMAIL]"
    assert ai.redact_personal_info(safe) == safe


def test_u04_category_boundary_and_vague_feedback():
    # Arrange
    items = [
        issue(1),
        issue(2, "UX/UI"),
        issue(3),
        issue(4, cause="Not enough information"),
    ]
    # Act
    groups = cluster_reviews(items)
    # Assert
    assert groups == [[1, 3], [2]]


def test_u04_same_category_different_issues_stay_separate():
    # Arrange
    items = [issue(1, cause="Sync freezes"), issue(2, cause="Login error")]
    # Act
    result = cluster_reviews(items)
    # Assert
    assert result == [[1], [2]]


def test_u05_three_distinct_links_required():
    # Arrange
    rows = [review(i) for i in (1, 2, 3)]
    labels = [issue(r.id) for r in rows]
    groups = [[1, 2, 2, 99], [3, 1, 2, 3]]
    # Act
    cards = generate_tasks(rows, labels, groups)
    # Assert
    assert len(cards) == 1
    assert cards[0].review_ids == [3, 1, 2]
    assert cards[0].priority == "Critical"


def test_u06_two_timeouts_then_fallback(monkeypatch):
    # Arrange
    client, sleep = Mock(), Mock()
    monkeypatch.setattr(ai.time, "sleep", sleep)
    ok = Mock(text=json.dumps([issue(1).model_dump()]))
    send = client.models.generate_content
    send.side_effect = [TimeoutError(), TimeoutError(), ok]
    # Act
    result = ai.analyze_batch(client, [review(1)])
    # Assert
    assert result == [issue(1)]
    assert sleep.call_args_list == [call(2), call(4)]
    models = [c.kwargs["model"] for c in send.call_args_list]
    assert models == [ai.MODEL_NAMES[i] for i in (0, 0, 1)]
