import pytest

from backend.evaluate_ai import inputs, load_cases, score


def test_evaluation_is_separate_and_blind():
    cases = load_cases()
    assert len(cases) == 30
    assert len({c["category"] for c in cases}) == 5
    assert len({c["sentiment"] for c in cases}) == 3
    for review in inputs(cases):
        assert not {"criterion", "keywords", "category", "sentiment"} & set(
            review.model_dump()
        )


def test_keyword_hit_cannot_certify_cause():
    case = load_cases()[0]
    text = "PDF export freezes due to a confirmed memory leak"
    result = dict(
        review_id=case["id"],
        category="Crash/Bug",
        sentiment="Negative",
        score=-1,
        root_cause=text,
    )
    auto = score([case], [result])
    assert auto["matches"]["keyword_or_exact_label"] == 1
    assert auto["human_review"] == "Not Verified"
    judgment = dict(
        review_id=case["id"],
        correct=True,
        hallucinated=True,
        root_cause=text,
        reason="No memory leak evidence",
    )
    human = score([case], [result], [judgment])["human_review"]
    assert human["correct"] == 0 and human["hallucinations"] == 1
    assert not human["meets_synthetic_criterion"]
    with pytest.raises(ValueError):
        score([case], [result, result])
    with pytest.raises(ValueError):
        score([case], [result], [])
    with pytest.raises(ValueError):
        score([case], [result], [{**judgment, "root_cause": "Different run"}])
    assert score([case], [])["missing_ids"] == [case["id"]]


def test_cli_scores_saved_predictions_without_inference(
    tmp_path, monkeypatch, capsys
):
    import json
    import sys
    from backend.evaluate_ai import main

    case = load_cases()[0]
    path = tmp_path / "fixture.json"
    path.write_text(
        json.dumps(
            [
                dict(
                    review_id=case["id"],
                    category="Crash/Bug",
                    sentiment="Negative",
                    score=-0.5,
                    root_cause="Invoice PDF export freezes",
                )
            ]
        )
    )
    monkeypatch.setattr(
        sys, "argv", ["evaluate_ai", "--predictions", str(path)]
    )
    main()
    output = capsys.readouterr().out
    assert '"available": 1' in output
    assert '"human_review": "Not Verified"' in output
