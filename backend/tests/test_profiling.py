"""Offline component tests. No DB, credentials or model access."""

import json
from threading import Barrier, Lock
from types import SimpleNamespace

import pytest

from backend.benchmark_ai import MockClient, load_reviews
from backend.services import profiling
from backend.services import review_analyzer as ai
from backend.services.profiling import Profile


@pytest.mark.parametrize("size,workers", [(10, 2), (20, 2), (25, 2), (20, 3)])
def test_workers_overlap_and_preserve_order(size, workers, monkeypatch):
    # Profile overrides must leave the original 10x2 baseline intact.
    monkeypatch.setattr(ai, "BATCH_SIZE", 10)
    barrier = Barrier(workers, timeout=5)
    lock = Lock()
    started = []

    class Concurrent(MockClient):
        def generate_content(self, **kwargs):
            with lock:
                started.append(1)
                first_wave = len(started) <= workers
            if first_wave:
                barrier.wait()
            return super().generate_content(**kwargs)

    rows = load_reviews(100)
    profile = Profile(size, workers, Concurrent)
    with profile.capture():
        output = ai.analyze_reviews(rows)

    assert [a.review_id for a in output] == list(range(1, 101))
    report = profile.report()
    assert report["workers"] == workers
    assert len(started) == report["requests"] == 100 // size
    assert [b["reviews"] for b in report["batches"]] == [size] * (100 // size)
    assert profiling.current() is None
    assert (ai.BATCH_SIZE, ai.MAX_WORKERS) == (10, 2)


def test_retry_clock_fallback_validation_and_numeric_usage(monkeypatch):
    now = 0
    waits = []
    models = []

    def advance(seconds):
        nonlocal now
        now += seconds

    def wait(seconds):
        waits.append(seconds)
        advance(seconds)

    class Script(MockClient):
        def generate_content(self, **kwargs):
            models.append(kwargs["model"])
            advance(0.25)
            if len(models) == 1:
                raise ai.errors.APIError(429, {"error": {"message": "private error"}})
            result = super().generate_content(**kwargs)
            if len(models) == 2:
                result.text = "invalid private payload"
            elif len(models) == 3:
                result.text = json.dumps(json.loads(result.text) * 2)
            else:
                result.usage_metadata = SimpleNamespace(
                    prompt_token_count=14,
                    candidates_token_count=8,
                    total_token_count=22,
                    thoughts_token_count="private",
                    other="private",
                )
            return result

    monkeypatch.setattr(profiling, "perf_counter", lambda: now)
    monkeypatch.setattr(ai.time, "sleep", wait)
    profile = Profile(10, 1, Script)
    with profile.capture():
        assert len(ai.analyze_reviews(load_reviews(20)[:10])) == 10

    report = profile.report()
    (batch,) = report["batches"]
    assert models == [ai.MODEL_NAMES[i] for i in (0, 1, 2, 2)]
    assert waits == [2, 4, 8]
    assert batch["attempt_count"] == 4 and batch["status"] == "success"
    assert batch["retry_wait_ms"] == 14000
    assert batch["request_ms"] == 1000
    assert batch["fallback_ms"] == 750
    assert report["wall"]["total_pipeline_ms"] == 15000
    assert batch["tokens_reported"] == 22 and batch["attempts_with_token_totals"] == 1
    first, malformed, duplicate, ok = batch["attempts"]
    assert first["http_status"] == 429
    assert [a["error_kind"] for a in (first, malformed, duplicate)] == [
        "provider",
        "parsing",
        "validation",
    ]
    assert [a["retry_wait_ms"] for a in (first, malformed, duplicate)] == [
        2000,
        4000,
        8000,
    ]
    assert "parse_ms" in malformed and "validation_ms" not in malformed
    assert "validation_ms" in duplicate
    assert [a["status"] for a in batch["attempts"]] == ["failed"] * 3 + ["success"]
    assert ok["prompt_token_count"] == 14 and ok["candidates_token_count"] == 8
    assert "private" not in json.dumps(report)


def test_output_mask_is_excluded_from_validation(monkeypatch):
    clock = iter([0, 1, 1, 2, 4, 7])
    monkeypatch.setattr(profiling, "perf_counter", lambda: next(clock))
    row = load_reviews(20)[0]
    raw = json.dumps(
        [
            dict(
                review_id=row.id,
                category="Crash/Bug",
                sentiment="Negative",
                score=-0.5,
                root_cause="Crash reported by @alias",
            )
        ]
    )
    trace = {}
    result = ai.parse_response(raw, [row], trace=trace)
    assert result[0].root_cause == "Crash reported by [NICKNAME]"
    assert trace == {"parse_ms": 1000, "output_mask_ms": 2000, "validation_ms": 4000}


def test_worker_sum_is_not_wall_clock(monkeypatch):
    clock = iter([0, 1])
    monkeypatch.setattr(profiling, "perf_counter", lambda: next(clock))
    profile = Profile(10, 2, MockClient)
    with profile.capture():
        for index in (1, 2):
            profile.new_batch(index, 10)["batch_wall_ms"] = 900
    report = profile.report()
    assert report["worker_sums"]["batch_wall_ms"] == 1800
    assert report["wall"]["total_pipeline_ms"] == 1000
    with pytest.raises(ValueError), profile.capture():
        pytest.fail("profile was reused")


@pytest.mark.parametrize("size,workers", [(0, 1), (1, -1), (True, 1)])
def test_invalid_config(size, workers):
    with pytest.raises(ValueError):
        Profile(size, workers, MockClient)
