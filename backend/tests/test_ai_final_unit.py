"""Pure A2–A5 checks, no session, API or provider access."""

import json

import pytest

from backend.benchmark_ai import MockClient, load_reviews
from backend.schemas import Analysis
from backend.services import pending, privacy
from backend.services import review_analyzer as ai
from backend.services.clustering import cluster_reviews
from backend.services.evidence import INSUFFICIENT
from backend.services.profiling import Profile
from backend.services.task_generator import generate_tasks


def issue(i, cause="Crash during login", category="Crash/Bug"):
    return Analysis(
        review_id=i,
        root_cause=cause,
        category=category,
        sentiment="Negative",
        score=-0.8,
    )


@pytest.mark.parametrize(
    "left,right",
    [
        ("App closes unexpectedly during sign-in", "Login crash"),
        ("Shuts down unexpectedly on log in", "Authentication crash"),
        ("Charged twice for subscription", "Duplicate subscription charge"),
    ],
)
def test_paraphrases_and_counterexamples(left, right):
    items = [
        issue(1, left),
        issue(2, right),
        issue(3, left, "UX/UI"),
        issue(4, "Broken PDF attachment"),
        issue(5, INSUFFICIENT),
    ]
    assert cluster_reviews(items) == [[1, 2], [3], [4]]


def test_navigation_10_to_13_with_representative_causes():
    # Use the actual synthetic wording as a proxy, not a replay of Gemini summaries.
    rows = load_reviews(20)[9:13]
    items = [issue(r.id, r.text, "UX/UI") for r in rows]
    assert cluster_reviews(items) == [[10, 11, 12, 13]]
    items.append(issue(14, "Navigation menu buttons overlap", "UX/UI"))
    assert cluster_reviews(items)[0] == [10, 11, 12, 13]


def test_duplicate_id_never_creates_a_task():
    rows = load_reviews(20)
    items = [issue(1), issue(1), issue(2), issue(2, "Other error", "Other")]
    assert cluster_reviews(items) == [[1, 2]]
    assert generate_tasks(rows, items, cluster_reviews(items)) == []


def test_delta_uses_model_fields_and_verified_versions():
    rows = load_reviews(20)[:6]
    versions = {r.id: privacy.fingerprint(r) for r in rows[:-1]}
    saved = {r.id: issue(r.id) for r in rows}
    rows[0].status, rows[0].cluster_id = "Analysed", 32
    rows[1].rating = 5 if rows[1].rating != 5 else 1
    rows[2].title += "!"
    rows[3].text += "!"
    assert pending._changed(rows, versions, saved, {5}) == rows[1:]
    assert pending._changed(rows[:1], versions, {}, set()) == rows[:1]


@pytest.mark.parametrize(
    "value",
    [
        "Ｆｉｘｔｕｒｅ＠example.org",
        "user.test+fixture@örnek.com",
        "https://fixture.example/u?secret=abc",
        "fixture.example/u?id=123",
        "192.0.2.1",
        "+1 (202) 555-0100",
        "phone: 5551234",
        "1234567890123456",
        "@fixture.123",
        "reviewer: fixture",
        "Fi\u200bxture",
    ],
)
def test_contacts_excluded(value):
    assert privacy.redact_personal_info(value, "Fixture") in {
        "[NICKNAME]",
        "[URL]",
        "[EMAIL]",
        "[IP]",
        "[PHONE]",
    }


def test_provider_cannot_claim_a_manual_correction_or_id():
    payload = issue(1).model_dump()
    payload.update(user_edited=True, id=42)
    (result,) = ai.parse_response(json.dumps([payload]), load_reviews(20)[:1])
    assert result.id is None and not result.user_edited


def test_pinned_model_and_compact_payload_are_run_local():
    rows = load_reviews(20)
    rows[0].text = 'Ünicode\n    "Reviews:"   end'
    data = ai._masked_reviews(rows)
    compact = ai._prompt(data, compact=True)
    assert len(compact.encode()) < len(ai._prompt(data).encode())
    assert (
        json.JSONDecoder().raw_decode(compact.split("Reviews:", 1)[1].lstrip())[0]
        == data
    )
    profile = Profile(20, 2, MockClient, model=ai.MODEL_NAMES[1], compact=True)
    with profile.capture():
        assert len(ai.analyze_reviews(rows)) == 20
    assert profile.report()["batches"][0]["models"] == ai.MODEL_NAMES[1]
    normal = Profile(10, 2, MockClient)
    with normal.capture():
        ai.analyze_reviews(rows)
    assert [b["models"] for b in normal.report()["batches"]] == [ai.MODEL_NAMES[0]] * 2
    with pytest.raises(ValueError):
        Profile(20, 2, MockClient, model="unknown")


def test_protected_edit_does_not_replace_fresh_evidence():
    old = issue(1, category="UX/UI").model_copy(update={"user_edited": True})
    fresh = issue(1, "Updated evidence")
    (merged,) = pending._keep_edits([fresh], {1: old})
    assert merged.category == old.category and merged.user_edited
    assert merged.root_cause == fresh.root_cause and fresh.category == "Crash/Bug"


def test_alias_with_spaces_and_bare_domain():
    result = privacy.redact_personal_info(
        "Reviewer: Example Alias via fixture.example", "Example Alias"
    )
    assert "Example" not in result and "Alias" not in result and "fixture" not in result


def test_release_defaults_without_profile(monkeypatch):
    from threading import Barrier

    assert (ai.BATCH_SIZE, ai.MAX_WORKERS, ai.DEFAULT_COMPACT) == (20, 2, True)
    assert ai.MODEL_NAMES == [
        "gemini-3.5-flash-lite",
        "gemini-3.5-flash",
        "gemini-3.6-flash",
    ]
    rows = load_reviews(100)
    rows[0].text = "Ödeme hatası @private_user"
    calls = {}
    barrier = Barrier(2, timeout=5)

    class Capture(MockClient):
        def generate_content(self, **kwargs):
            prompt = kwargs["contents"]
            data, _ = json.JSONDecoder().raw_decode(
                prompt.split("Reviews:", 1)[1].lstrip()
            )
            first = data[0]["review_id"]
            calls[first] = (kwargs["model"], prompt)
            if first in (1, 21):
                barrier.wait()
            return super().generate_content(**kwargs)

    monkeypatch.setattr(ai, "_gemini_client", lambda key: Capture())
    results = ai.analyze_reviews(rows)
    assert [item.review_id for item in results] == list(range(1, 101))
    assert sorted(calls) == [1, 21, 41, 61, 81]
    for start, (model, prompt) in calls.items():
        assert model == "gemini-3.5-flash-lite"
        assert prompt == ai._prompt(
            ai._masked_reviews(rows[start - 1 : start + 19]), compact=True
        )
        assert "private_user" not in prompt
    assert "Ödeme hatası [NICKNAME]" in calls[1][1]


def test_release_fallback_order_and_validation(monkeypatch):
    calls, waits = [], []

    class Outage(MockClient):
        def generate_content(self, **kwargs):
            calls.append(kwargs["model"])
            if len(calls) <= 2:
                raise TimeoutError()
            response = super().generate_content(**kwargs)
            if len(calls) == 3:
                response.text = "[]"
            return response

    monkeypatch.setattr(ai.time, "sleep", waits.append)
    assert len(ai.analyze_batch(Outage(), load_reviews(20))) == 20
    assert calls == [
        "gemini-3.5-flash-lite",
        "gemini-3.5-flash-lite",
        "gemini-3.5-flash",
        "gemini-3.6-flash",
    ]
    assert waits == [2, 4, 8]


def test_profile_overrides_restore_release_defaults(monkeypatch):
    seen = []

    class Capture(MockClient):
        def generate_content(self, **kwargs):
            seen.append((kwargs["model"], kwargs["contents"]))
            return super().generate_content(**kwargs)

    rows = load_reviews(20)
    profile = Profile(10, 1, Capture, model="gemini-3.5-flash", compact=False)
    with profile.capture():
        ai.analyze_reviews(rows)
    monkeypatch.setattr(ai, "_gemini_client", lambda key: Capture())
    ai.analyze_reviews(rows)
    assert seen == [
        ("gemini-3.5-flash", ai._prompt(ai._masked_reviews(rows[:10]), compact=False)),
        ("gemini-3.5-flash", ai._prompt(ai._masked_reviews(rows[10:]), compact=False)),
        ("gemini-3.5-flash-lite", ai._prompt(ai._masked_reviews(rows), compact=True)),
    ]
