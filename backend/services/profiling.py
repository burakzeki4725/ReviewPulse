"""Opt-in A1 timings. Only scalar counters and controlled labels enter reports."""

from contextlib import contextmanager, nullcontext
from contextvars import ContextVar
from dataclasses import dataclass, field
from time import perf_counter
from typing import Callable

DEFAULT_COMPACT = True
_active = ContextVar("ai_profile", default=None)


def current():
    return _active.get()


@contextmanager
def _measure(metrics, name):
    start = perf_counter()
    try:
        yield
    finally:
        metrics[name] = metrics.get(name, 0.0) + (perf_counter() - start) * 1000


def timer(metrics, name):
    return _measure(metrics, name) if metrics is not None else nullcontext()


def stage(name):
    profile = current()
    return timer(profile.timings if profile else None, name)


def record_usage(attempt, response):
    """Whitelist SDK counts. Absent metadata is unknown, not zero."""
    usage = getattr(response, "usage_metadata", None)
    for key in (
        "prompt_token_count",
        "candidates_token_count",
        "thoughts_token_count",
        "cached_content_token_count",
        "tool_use_prompt_token_count",
        "total_token_count",
    ):
        count = usage.get(key) if isinstance(usage, dict) else getattr(usage, key, None)
        if type(count) is int and count >= 0:
            attempt[key] = count


@dataclass
class Profile:
    batch_size: int
    concurrency: int
    mock_factory: Callable | None = field(default=None, repr=False)
    model: str | None = None
    compact: bool = DEFAULT_COMPACT
    timings: dict = field(default_factory=dict, init=False)
    batches: list = field(default_factory=list, init=False)

    def __post_init__(self):
        if self.model is not None:
            from .review_analyzer import MODEL_NAMES

            if self.model not in MODEL_NAMES:
                raise ValueError("Unknown benchmark model")
        if any(
            type(n) is not int or n < 1 for n in (self.batch_size, self.concurrency)
        ):
            raise ValueError("Batch size and concurrency must be positive integers")

    @contextmanager
    def capture(self):
        if self.timings:
            raise ValueError("Use one profile per run")
        token = _active.set(self)
        try:
            with stage("total_pipeline_ms"):
                yield
        finally:
            _active.reset(token)

    def new_batch(self, number, count):
        # Allocate in input order on the caller. Each worker owns only its row.
        row = dict(batch=number, reviews=count, status="failed", attempts=[])
        if self.model:
            row["pinned_model"] = self.model
        row["compact"] = self.compact
        self.batches.append(row)
        return row

    def report(self):
        batches = []
        for row in self.batches:
            attempts = row["attempts"]
            tokens = [
                a["total_token_count"] for a in attempts if "total_token_count" in a
            ]
            batches.append(
                {
                    **row,
                    "models": ", ".join(dict.fromkeys(a["model"] for a in attempts)),
                    "attempt_count": len(attempts),
                    "tokens_reported": sum(tokens) if tokens else None,
                    "attempts_with_token_totals": len(tokens),
                    "request_ms": sum(a["request_ms"] for a in attempts),
                    "retry_wait_ms": sum(a.get("retry_wait_ms", 0) for a in attempts),
                    # Subset of attempt time. Never add this to request or wall time.
                    "fallback_ms": sum(
                        a["elapsed_ms"] for a in attempts if a["fallback"]
                    ),
                    "parse_ms": sum(a.get("parse_ms", 0) for a in attempts),
                    "validation_ms": sum(a.get("validation_ms", 0) for a in attempts),
                    "pii_masking_ms": row.get("input_mask_ms", 0)
                    + sum(a.get("output_mask_ms", 0) for a in attempts),
                }
            )
        fields = (
            "batch_wall_ms",
            "client_setup_ms",
            "prompt_ms",
            "pii_masking_ms",
            "request_ms",
            "parse_ms",
            "validation_ms",
            "retry_wait_ms",
            "fallback_ms",
        )
        return {
            "provider": "mock" if self.mock_factory is not None else "gemini",
            "batch_size": self.batch_size,
            "concurrency": self.concurrency,
            "workers": min(self.concurrency, len(batches)),
            "wall": dict(self.timings),
            "worker_sums": {k: sum(b.get(k, 0) for b in batches) for k in fields},
            "requests": sum(b["attempt_count"] for b in batches),
            "batches": batches,
        }
