"""No network or live provider calls in these import format checks."""

import pytest

from backend.services import import_reviews


@pytest.mark.parametrize(
    "filename,data",
    [
        ("reviews.csv", b"rating,text,text,date\n1,x,y,2026-01-01"),
        ("reviews.json", b'{"text": "not a review list"}'),
        ("reviews.json", b"\xff"),
        ("reviews.csv", b'rating,text,date\n1,"unterminated,2026-01-01'),
    ],
)
def test_invalid_upload_formats(filename, data):
    with pytest.raises(import_reviews.InvalidUpload):
        import_reviews.parse_upload(filename, data)


def test_validate_rows_without_coercing_booleans_or_invalid_dates():
    rows, skipped = import_reviews.parse_upload(
        "sample.JSON",
        b"""[
        {"id": 8, "rating": "1", "text": "Crash", "date": "2026-01-01T18:00:00-07:00"},
        {"rating": true, "text": "Crash", "date": "2026-01-01"},
        {"rating": 1, "text": "   ", "date": "2026-01-01"},
        {"rating": 1, "text": "Crash", "date": "2026-02-30"}
    ]""",
    )
    assert skipped == 3 and len(rows) == 1
    assert rows[0].external_id == "8"
    assert rows[0].date == "2026-01-02T01:00:00+00:00"


def test_stable_file_key_and_source_namespaces():
    row = import_reviews.ImportedReview(
        rating=2, text="Crash", date="2026-01-01", nickname="Casey"
    )
    key = import_reviews._external_id(row, "file")
    assert key == import_reviews._external_id(
        row.model_copy(update={"country": "US"}), "file"
    )
    assert key != import_reviews._external_id(row, "app_store")
    assert key != import_reviews._external_id(
        row.model_copy(update={"external_id": key.split(":", 1)[1]}), "file"
    )


def test_app_store_pagination_uses_fixed_host_and_maps_author(monkeypatch):
    path_list = []
    entry = {
        "id": {"label": "1234"},
        "content": {"label": "Crash"},
        "im:rating": {"label": "1"},
        "updated": {"label": "2026-01-01T12:30:00-07:00"},
        "im:version": {"label": "1.2"},
        "title": {"label": "Help"},
        "author": {"name": {"label": "Test Author"}},
    }

    def store(client, path, **kwargs):
        path_list.append(path)
        if "/page=1/" in path:
            link = {
                "attributes": {
                    "rel": "next",
                    "href": "https://example.invalid/do-not-follow",
                }
            }
            return {
                "feed": {
                    "entry": [{"title": {"label": "App metadata"}}, entry],
                    "link": [link],
                }
            }
        return {"feed": {"entry": [dict(entry, id={"label": "1235"})]}}

    monkeypatch.setattr(import_reviews, "_store_json", store)
    monkeypatch.setenv("REVIEWPULSE_APP_STORE_COUNTRY", "tr")
    rows, skipped = import_reviews.fetch_store_reviews("9876")
    assert path_list == [
        f"/tr/rss/customerreviews/page={page}/id=9876/sortby=mostrecent/json"
        for page in (1, 2)
    ]
    assert skipped == 0 and [row.external_id for row in rows] == ["1234", "1235"]
    assert rows[0].nickname == "Test Author" and rows[0].country == "TR"
    assert "nickname" not in rows[0].model_dump()
