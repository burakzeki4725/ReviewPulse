import json
from unittest.mock import Mock

import pytest

from backend.schemas import Review
from backend.services.review_analyzer import (
    analyze_batch,
    redact_personal_info,
)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Mail a+b@example.co.uk", "Mail [EMAIL]"),
        ("Contact +90 (555) 123-45-67", "Contact [PHONE]"),
        ("(212) 555-0100", "[PHONE]"),
        ("WWW.example.org/a?user=test", "[URL]"),
        ("HTTPS://example.org/@profile", "[URL]"),
        ("By @üye.42!", "By [NICKNAME]!"),
        ("iOS 18.2, version 1.5", "iOS 18.2, version 1.5"),
    ],
)
def test_mask_contact_patterns(text, expected):
    assert redact_personal_info(text) == expected


@pytest.mark.parametrize("key", ["userName", "nickname", "reviewer_nickname"])
def test_import_metadata_stays_private(key):
    review = Review(
        id=1,
        title="MyAlias: sync",
        rating=2,
        date="2026-12-01",
        text="myalias @other_user a@example.org +1 212 555 0123",
        **{key: "MyAlias"},
    )
    assert "reviewer_nickname" not in review.model_dump()
    assert "reviewer_nickname" not in repr(review)
    client = Mock()
    client.models.generate_content.return_value.text = json.dumps(
        [
            dict(
                review_id=1,
                category="Crash/Bug",
                sentiment="Negative",
                score=-0.6,
                root_cause="Sync failed for MyAlias @other_user",
            )
        ]
    )
    result = analyze_batch(client, [review])
    prompt = client.models.generate_content.call_args.kwargs["contents"]
    for private in ("myalias", "@other_user", "a@example.org", "555 0123"):
        assert private not in prompt.lower()
        assert private not in result[0].root_cause.lower()
    assert result[0].root_cause == "Sync failed for [NICKNAME] [NICKNAME]"
