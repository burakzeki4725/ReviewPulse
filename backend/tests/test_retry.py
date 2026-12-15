import json
from unittest.mock import Mock, call

import httpx
import pytest
from google.genai import errors

from backend.schemas import Review
from backend.services import review_analyzer as ai


REVIEW = Review(id=1, text="Great!", rating=5, date="2026-12-01")
VALID = dict(
    review_id=1,
    category="Other",
    sentiment="Positive",
    score=0.8,
    root_cause="No issue reported",
)


def error(code):
    return errors.APIError(code, {"error": {"message": "synthetic"}})


@pytest.fixture
def sleep(monkeypatch):
    delay = Mock()
    monkeypatch.setattr(ai.time, "sleep", delay)
    return delay


@pytest.mark.parametrize(
    "failure",
    [
        httpx.ReadTimeout("offline"),
        httpx.ConnectError("offline"),
        error(429),
        error(500),
        error(503),
        error(504),
        Mock(text="{"),
    ],
)
def test_global_budget(failure, sleep):
    client = Mock()
    client.models.generate_content.side_effect = [failure] * 4
    with pytest.raises(RuntimeError):
        ai.analyze_batch(client, [REVIEW])
    calls = client.models.generate_content.call_args_list
    assert len(calls) == 4
    assert calls[-1].kwargs["model"] == ai.MODEL_NAMES[-1]
    assert sleep.call_args_list == [call(2), call(4), call(8)]


def test_unavailable_models(sleep):
    client = Mock()
    client.models.generate_content.side_effect = error(404)
    with pytest.raises(RuntimeError):
        ai.analyze_batch(client, [REVIEW])
    calls = client.models.generate_content.call_args_list
    assert [c.kwargs["model"] for c in calls] == ai.MODEL_NAMES
    assert sleep.call_args_list == [call(2), call(4)]


@pytest.mark.parametrize("code", [400, 401, 403])
def test_permanent_error_is_not_retried(code, sleep):
    client = Mock()
    client.models.generate_content.side_effect = error(code)
    with pytest.raises(RuntimeError, match="rejected"):
        ai.analyze_batch(client, [REVIEW])
    sleep.assert_not_called()
    assert client.models.generate_content.call_count == 1


@pytest.mark.parametrize(
    "bad",
    [
        {},
        [],
        [VALID, VALID],
        [dict(VALID, review_id=3)],
        [dict(VALID, score=-1)],
        [dict(VALID, sentiment="Neutral")],
        [dict(VALID, category="Bad category")],
        [dict(VALID, sentiment="Negative")],
        [dict(VALID, root_cause=None)],
        [{}],
    ],
)
def test_invalid_output_recovered(bad, sleep):
    client = Mock()
    client.models.generate_content.side_effect = [
        Mock(text=json.dumps(bad)),
        Mock(text=json.dumps([VALID])),
    ]
    assert ai.analyze_batch(client, [REVIEW])[0].review_id == 1
    sleep.assert_called_once_with(2)
