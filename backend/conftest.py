"""Isolate pytest from local data and live inference."""

import pytest

from backend import database
from backend.services import review_analyzer


@pytest.fixture(autouse=True)
def offline(tmp_path, monkeypatch):
    def block_client(*args, **kwargs):
        pytest.fail("Live inference is disabled during pytest")

    monkeypatch.setattr(database, "DB", tmp_path / "offline.db")
    monkeypatch.setattr(review_analyzer.genai, "Client", block_client)
    monkeypatch.setenv("GEMINI_API_KEY", "offline-only")
    monkeypatch.setenv("REVIEWPULSE_SCHEDULER", "0")
    monkeypatch.delenv("REVIEWPULSE_SETTINGS_KEY", raising=False)
