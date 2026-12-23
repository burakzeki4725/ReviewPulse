"""Final AI integration with real SQL transactions and offline inference only."""

from concurrent.futures import ThreadPoolExecutor
from threading import Event
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from backend import benchmark_ai as bench
from backend import database as store
from backend import models
from backend.main import app, reviews
from backend.schemas import Analysis
from backend.services import pending, pipeline, privacy
from backend.services import review_analyzer as ai
from backend.services.profiling import Profile
from backend.tests.fixtures_d4 import owner_headers


def outputs(items):
    return [
        Analysis(
            review_id=r.id,
            category="Crash/Bug",
            sentiment="Negative",
            score=-0.95,
            root_cause="Login crash",
        )
        for r in items
    ]


def append(i, project=1):
    with store.get_session_local().begin() as db:
        db.add(
            models.Review(
                id=i,
                project_id=project,
                text="Login crash",
                date="2026-12-01",
                rating=1,
            )
        )


@pytest.fixture
def board(monkeypatch):
    with bench._scratch_database(bench.load_reviews(20)[:3]):
        with store.get_session_local().begin() as db:
            db.add(models.Project(id=2, name="Two", app_id="two"))
            db.add(
                models.User(id=7, email="fixture@example.org", password_hash="disabled")
            )
            db.flush()
            db.add(models.ProjectMember(project_id=1, user_id=7, role="Developer"))
        append(99, 2)
        infer = Mock(side_effect=outputs)
        monkeypatch.setattr(pending, "analyze_reviews", infer)
        yield infer


def sent(infer):
    return [[r.id for r in call.args[0]] for call in infer.call_args_list]


def test_idle_restart_growth_and_edit_preserve_task(board):
    (first,) = pending.sync_project(1)["tasks"]
    with store.get_session_local().begin() as db:
        card = db.get(models.Task, first.id)
        card.status, card.assignee_id, card.due_date = "In Progress", 7, "2027-01-01"
    store.get_engine().dispose()
    assert pending.sync_project(1)["status"] == "idle"
    append(4)
    assert pending.sync_project(1)["processed"] == 1
    with store.get_session_local().begin() as db:
        db.get(models.Review, 2).text = "Changed feedback"
    assert pending.sync_project(1)["processed"] == 1
    assert pending.sync_project(1)["processed"] == 0
    assert sent(board) == [[1, 2, 3], [4], [2]]
    (latest,) = store.get_tasks(1)
    assert (latest.id, latest.cluster_id) == (first.id, first.cluster_id)
    assert latest.review_ids == [1, 2, 3, 4]
    assert (latest.status, latest.assignee_id, latest.due_date) == (
        "In Progress",
        7,
        "2027-01-01",
    )
    assert store.get_saved_analyses(2) == [] and store.get_tasks(2) == []


def test_partial_failure_recovery_with_append_and_edit(board):
    def outage(rows):
        raise ai.IncompleteAnalysis(outputs(rows[:2]), [3])

    board.side_effect = outage
    with pytest.raises(ai.IncompleteAnalysis):
        pending.sync_project(1)
    assert [a.review_id for a in store.get_saved_analyses()] == [1, 2]
    assert pending.pending_ids() == [3] and not store.get_tasks()
    append(4)
    with store.get_session_local().begin() as db:
        db.get(models.Review, 2).title = "A new title"
    pending.correct_category(1, 2, "UX/UI")
    assert pending.pending_ids() == [3]
    board.side_effect = outputs
    result = pending.sync_project(1)
    assert sent(board) == [[1, 2, 3], [2, 3, 4]]
    assert result["analyses"][1].category == "UX/UI"
    assert result["tasks"][0].review_ids == [1, 3, 4]
    assert pending.pending_ids() == []
    assert pending.sync_project(1)["status"] == "idle"


def test_same_project_busy_different_project_runs(board):
    entered, done = Event(), Event()

    def wait(rows):
        if rows[0].project_id == 1:
            entered.set()
            assert done.wait(5)
        return outputs(rows)

    board.side_effect = wait
    with ThreadPoolExecutor(1) as pool:
        future = pool.submit(pending.sync_project, 1)
        try:
            assert entered.wait(5)
            with pytest.raises(pending.AnalysisConflict):
                pending.sync_project(1)
            with pytest.raises(pending.AnalysisConflict):
                pending.run_project_analysis(reviews())
            with pytest.raises(pending.AnalysisConflict):
                pending.correct_category(1, 1, "Other")
            assert pending.sync_project(2)["processed"] == 1
        finally:
            done.set()
        assert future.result()["processed"] == 3
    assert sent(board) == [[1, 2, 3], [99]]
    assert [a.review_id for a in store.get_saved_analyses(2)] == [99]


def test_new_import_while_running_is_next_delta(board):
    def insert(rows):
        append(4)
        return outputs(rows)

    board.side_effect = insert
    pending.sync_project(1)
    board.side_effect = outputs
    pending.sync_project(1)
    assert sent(board) == [[1, 2, 3], [4]]
    (card,) = store.get_tasks()
    assert card.review_ids == [1, 2, 3, 4]


def test_edit_during_inference_rolls_back(board):
    def change(rows):
        with store.get_session_local().begin() as db:
            db.get(models.Review, 1).text = "Another issue"
        return outputs(rows)

    board.side_effect = change
    with pytest.raises(store.ClusterConflict, match="changed"):
        pending.sync_project(1)
    assert not store.get_tasks() and not store.get_saved_analyses()
    board.side_effect = outputs
    assert pending.sync_project(1)["processed"] == 3


def test_legacy_version_unknown_revalidated_once(board):
    pending.sync_project(1)
    with store.get_session_local().begin() as db:
        db.delete(db.get(models.AnalysisVersion, 2))
    assert pending.sync_project(1)["processed"] == 1
    assert pending.sync_project(1)["processed"] == 0
    assert sent(board)[1] == [2]


def test_project_and_category_validation(board):
    with pytest.raises(LookupError):
        pending.sync_project(333)
    with pytest.raises(ValueError):
        pending.sync_project(False)
    pending.sync_project(1)
    with pytest.raises(LookupError):
        pending.correct_category(2, 1, "Other")
    with pytest.raises(ValueError):
        pending.correct_category(1, 1, "bad")
    assert not store.get_saved_analyses()[0].user_edited
    assert board.call_count == 1


def test_manual_category_survives_explicit_refresh_and_pending_retry(monkeypatch):
    with TestClient(app, headers=owner_headers()) as client:
        base = "/api/projects/1/"
        infer = Mock(side_effect=outputs)
        monkeypatch.setattr(pipeline, "analyze_reviews", infer)
        first = client.post(base + "analyze").json()["tasks"][0]
        corrected = pending.correct_category(1, 1, "UX/UI")
        assert corrected.user_edited and corrected.category == "UX/UI"
        assert infer.call_count == 1
        (card,) = store.get_tasks()
        assert card.id == first["id"] and card.review_ids == list(range(2, 21))
        result = client.post(base + "analyze").json()
        assert (
            result["analyses"][0]["user_edited"]
            and result["analyses"][0]["category"] == "UX/UI"
        )
        assert result["tasks"][0]["review_ids"] == list(range(2, 21))
        infer.side_effect = ai.IncompleteAnalysis(outputs(reviews()[1:]), [1])
        assert client.post(base + "analyze").status_code == 503
        monkeypatch.setattr(pending, "analyze_reviews", outputs)
        recovered = client.post(base + "analyses/retry").json()
        assert recovered["analyses"][0]["category"] == "UX/UI"
        assert recovered["tasks"][0]["id"] == first["id"]
        assert not pending.pending_ids() and len(store.get_tasks()) == 1


def test_nickname_import_through_provider_and_export(tmp_path, capsys):
    captured = []

    class Capture(bench.MockClient):
        def generate_content(self, **kwargs):
            captured.append(kwargs["contents"])
            return super().generate_content(**kwargs)

    with bench._scratch_database(bench.load_reviews(20)[:1]):
        with store.get_session_local().begin() as db:
            row = db.get(models.Review, 1)
            row.title = "AliasFixture and AliasFixture@fixture.example"
            row.text = (
                "ＡliasFixture https://fixture.example/private +1 202 555 0123 @fixture"
            )
            db.flush()
            privacy.register_nickname(db, row, "AliasFixture")
        with store.get_session_local()() as db:
            assert "AliasFixture" in db.get(models.Review, 1).title
            assert "AliasFixture" not in db.get(models.ReviewMask, 1).spans
        profile = Profile(10, 2, Capture)
        with profile.capture():
            assert pending.sync_project(1)["processed"] == 1
        assert pending.sync_project(1)["status"] == "idle"
        bench.export_report(profile.report(), tmp_path / "reports")
        reports = "".join(f.read_text() for f in (tmp_path / "reports").iterdir())
        assert all(
            mark in captured[0]
            for mark in ("[EMAIL]", "[NICKNAME]", "[PHONE]", "[URL]")
        )
        printed = capsys.readouterr()
        for text in captured + [reports, printed.out, printed.err]:
            for secret in (
                "aliasfixture",
                "fixture.example",
                "555 0123",
                "@fixture",
                "offline-only",
            ):
                assert secret not in text.casefold()
        with store.get_session_local().begin() as db:
            db.get(models.Review, 1).text += " edited"
        with pytest.raises(store.ClusterConflict, match="nickname"):
            pending.sync_project(1)
        assert len(captured) == 1
        with store.get_session_local().begin() as db:
            db.delete(db.get(models.Project, 1))
        with store.get_session_local()() as db:
            assert db.get(models.ReviewMask, 1) is None
            assert db.get(models.AnalysisVersion, 1) is None


def test_correction_below_threshold_keeps_workflow_and_current_sources(board):
    (task,) = pending.sync_project(1)["tasks"]
    pending.correct_category(1, 1, "UX/UI")
    (reduced,) = store.get_tasks()
    assert reduced.id == task.id and reduced.review_ids == [2, 3]
    assert "Related reviews: 2" in reduced.description
    assert reviews()[0].cluster_id is None
    append(4)
    pending.sync_project(1)
    (restored,) = store.get_tasks()
    assert restored.id == task.id and restored.review_ids == [2, 3, 4]
    assert sent(board) == [[1, 2, 3], [4]]


def test_stale_mask_prevents_http_inference(monkeypatch):
    infer = Mock()
    monkeypatch.setattr(pipeline, "analyze_reviews", infer)
    with TestClient(app, headers=owner_headers()) as client:
        with store.get_session_local().begin() as db:
            row = db.get(models.Review, 1)
            privacy.register_nickname(db, row, "AliasFixture")
            row.title = "Unregistered edit by AliasFixture"
        response = client.post("/api/projects/1/analyze")
        assert response.status_code == 409 and "AliasFixture" not in response.text
        infer.assert_not_called()
