"""Isolated D4 recovery tests for the coordinator, with no SQL or provider."""

from unittest.mock import Mock

import pytest

from backend.schemas import Review
from backend.services import pending


@pytest.fixture
def store(monkeypatch):
    repo = Mock()
    monkeypatch.setattr(pending, "database", repo)
    return repo


def test_u07_stale_snapshot_stops_before_inference(store, monkeypatch):
    # Arrange
    store.get_pending_rows.return_value = [{"review_id": 2, "snapshot": "stale"}]
    analyze = Mock()
    monkeypatch.setattr(pending, "analyze_reviews", analyze)
    # Act
    with pytest.raises(pending.AnalysisConflict, match="Reviews changed"):
        pending.run_project_analysis([], retry_only=True)
    # Assert
    analyze.assert_not_called()
    store.publish_analysis.assert_not_called()


def test_u07_restore_input_order(store, monkeypatch):
    # Arrange
    reviews = [Review(id=i, text="Crash", rating=1, date="2026-12-16") for i in (2, 1)]
    saved, recovered = Mock(review_id=1), Mock(review_id=2)
    store.get_pending_rows.return_value = [
        {"review_id": 2, "snapshot": pending._snapshot(reviews)}
    ]
    store.get_saved_analyses.return_value = [saved]
    analyze = Mock(return_value=[recovered])
    build = Mock(return_value={"analyses": [recovered, saved], "tasks": []})
    monkeypatch.setattr(pending, "analyze_reviews", analyze)
    monkeypatch.setattr(pending, "build_results", build)
    store.publish_analysis.return_value = []
    # Act
    result = pending.run_project_analysis(reviews, retry_only=True)
    # Assert
    analyze.assert_called_once_with([reviews[0]])
    build.assert_called_once_with(reviews, [recovered, saved])
    store.publish_analysis.assert_called_once_with([recovered, saved], [], 1)
    assert result["status"] == "success"


def test_u07_release_after_write_error(store, monkeypatch):
    # Arrange
    store.get_pending_rows.return_value = []
    monkeypatch.setattr(
        pending, "run_pipeline", Mock(return_value={"analyses": [], "tasks": []})
    )
    store.publish_analysis.side_effect = OSError("disk full")
    # Act
    with pytest.raises(OSError, match="disk full"):
        pending.run_project_analysis([])
    # Assert
    assert pending.run_project_analysis([], retry_only=True)["status"] == "idle"
    store.publish_analysis.assert_called_once_with([], [], 1)
