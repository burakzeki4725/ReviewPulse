"""Validate external review data and save it with its import-only privacy metadata."""

import csv
import io
import json
import os
import re
from dataclasses import dataclass
from datetime import date, datetime, timezone
from hashlib import sha256

import httpx
from pydantic import AliasChoices, Field, ValidationError, field_validator
from sqlalchemy import select

from ..models import Review, ReviewMask
from ..schemas import ReviewCreate
from .privacy import StaleMask, fingerprint, model_input, register_nickname

MAX_UPLOAD = 10 * 1024 * 1024
APP_STORE = "https://itunes.apple.com"


class InvalidUpload(ValueError):
    pass


class StoreUnavailable(Exception):
    pass


class StoreAppNotFound(Exception):
    pass


def review_date(value: str) -> str:
    if len(value) == 10:
        return date.fromisoformat(value).isoformat()
    parsed = datetime.fromisoformat(
        value[:-1] + "+00:00" if value.endswith("Z") else value
    )
    if not parsed.tzinfo:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc).isoformat(timespec="seconds")


class ImportedReview(ReviewCreate):
    title: str = Field(default="", max_length=255)
    text: str = Field(min_length=1, max_length=100_000)
    date: str = Field(max_length=64)
    app_version: str = Field(default="", max_length=64)
    country: str = Field(default="", max_length=16)
    source: str = Field(default="file", max_length=32)
    external_id: str | None = Field(
        default=None, max_length=110, validation_alias=AliasChoices("external_id", "id")
    )
    nickname: str | None = Field(
        default=None,
        max_length=255,
        exclude=True,
        repr=False,
        validation_alias=AliasChoices(
            "reviewer_nickname", "nickname", "userName", "author"
        ),
    )

    @field_validator("date")
    @classmethod
    def normalize_date(cls, value):
        try:
            return review_date(value)
        except (ValueError, OverflowError):
            raise ValueError("Review date must use ISO 8601") from None

    @field_validator("title", "app_version", "country", mode="before")
    @classmethod
    def empty_optional_field(cls, value):
        return "" if value is None else value

    @field_validator("rating", mode="before")
    @classmethod
    def validate_rating(cls, value):
        if type(value) not in (int, str):
            raise ValueError("Rating must be an integer")
        return value

    @field_validator("external_id", mode="before")
    @classmethod
    def normalize_id(cls, value):
        if type(value) is int:
            return str(value)
        return value.strip() or None if isinstance(value, str) else value

    @field_validator(
        "title", "text", "nickname", "external_id", "app_version", "country", "source"
    )
    @classmethod
    def validate_text(cls, value):
        if value is not None:
            value.encode("utf-8")
            if "\x00" in value:
                raise ValueError("Text contains a null character")
        return value

    @field_validator("text")
    @classmethod
    def require_text(cls, value):
        if not value.strip():
            raise ValueError("Review text is required")
        return value


@dataclass
class ImportCounts:
    imported: int = 0
    updated: int = 0
    skipped: int = 0


def _validate_rows(raw_rows):
    rows, skipped = [], 0
    for row in raw_rows:
        try:
            rows.append(ImportedReview.model_validate(row))
        except ValidationError:
            skipped += 1
    return rows, skipped


def parse_upload(filename, data):
    try:
        content = data.decode("utf-8-sig")
        if filename.lower().endswith(".json"):
            records = json.loads(content)
            if not isinstance(records, list):
                raise InvalidUpload("Use a JSON array of review objects")
        elif filename.lower().endswith(".csv"):
            reader = csv.DictReader(io.StringIO(content, newline=""), strict=True)
            headers = reader.fieldnames or []
            if not {"rating", "text", "date"}.issubset(headers) or len(headers) != len(
                set(headers)
            ):
                raise InvalidUpload(
                    "Use unique CSV columns including rating, text and date"
                )
            records = (row if None not in row else None for row in reader)
        else:
            raise InvalidUpload("Choose a .csv or .json file")
        return _validate_rows(records)
    except InvalidUpload:
        raise
    except (ValueError, csv.Error, RecursionError):
        raise InvalidUpload("Upload a valid UTF-8 CSV or JSON file") from None


def store_country():
    country = os.getenv("REVIEWPULSE_APP_STORE_COUNTRY", "us").lower()
    if not re.fullmatch(r"[a-z]{2}", country):
        raise StoreUnavailable("Configure a two-letter App Store storefront")
    return country


def _store_json(client, path, **kwargs):
    try:
        response = client.get(APP_STORE + path, **kwargs)
        response.raise_for_status()
        return response.json()
    except (httpx.HTTPError, ValueError):
        raise StoreUnavailable(
            "App Store could not be reached. Try again later."
        ) from None


def validate_app_id(app_id):
    if not re.fullmatch(r"[0-9]{1,20}", app_id) or int(app_id) == 0:
        raise StoreAppNotFound("Enter a numeric App Store app ID")
    with httpx.Client(timeout=8) as client:
        result = _store_json(
            client,
            "/lookup",
            params={"id": app_id, "country": store_country(), "entity": "software"},
        )
    if not isinstance(result, dict) or not isinstance(result.get("results"), list):
        raise StoreUnavailable("App Store returned an invalid app lookup response")
    if not any(
        isinstance(app, dict) and str(app.get("trackId")) == str(int(app_id))
        for app in result["results"]
    ):
        raise StoreAppNotFound(
            "App Store app ID was not found in the configured storefront"
        )
    return str(int(app_id))


def fetch_store_reviews(app_id):
    if not re.fullmatch(r"[1-9][0-9]{0,19}", app_id):
        raise StoreAppNotFound("Enter a valid App Store app ID")
    country = store_country()
    rows = []
    with httpx.Client(timeout=8) as client:
        for page in range(1, 11):
            endpoint = (
                f"/{country}/rss/customerreviews/page={page}/id={app_id}"
                "/sortby=mostrecent/json"
            )
            document = _store_json(client, endpoint)
            try:
                feed = document["feed"]
                entries = feed.get("entry", [])
                if not isinstance(entries, list):
                    raise ValueError
                for entry in entries:
                    if (
                        "im:rating" not in entry
                    ):  # Some storefronts include an app summary.
                        continue
                    rows.append(
                        {
                            "external_id": entry["id"]["label"],
                            "rating": entry["im:rating"]["label"],
                            "text": entry["content"]["label"],
                            "date": entry["updated"]["label"],
                            "title": entry.get("title", {}).get("label", ""),
                            "app_version": entry.get("im:version", {}).get("label", ""),
                            "nickname": entry.get("author", {})
                            .get("name", {})
                            .get("label"),
                            "source": "app_store",
                            "country": country.upper(),
                        }
                    )
                if not entries or not any(
                    link["attributes"].get("rel") == "next"
                    for link in feed.get("link", [])
                ):
                    break
            except (AttributeError, TypeError, ValueError, KeyError):
                raise StoreUnavailable(
                    "App Store returned an invalid review feed"
                ) from None
    return _validate_rows(rows)


def _external_id(item, namespace):
    if item.external_id:
        return f"{namespace}:id:{item.external_id}"
    encoded = json.dumps(
        [item.rating, item.title, item.text, item.date], ensure_ascii=False
    )
    return f"{namespace}:content:{sha256(encoded.encode()).hexdigest()}"


def save_reviews(db, project_id, rows, skipped, *, namespace):
    """Caller owns the project lock and transaction, including job enqueue."""
    counts = ImportCounts(skipped=skipped)
    unique = {}
    for item in rows:
        source = (
            "app_store"
            if item.source == "app_store" and item.external_id
            else namespace
        )
        key = _external_id(item, source)
        if key in unique:
            counts.skipped += 1
            continue
        unique[key] = item
    all_keys = list(unique)
    for index in range(0, len(all_keys), 500):
        keys = all_keys[index : index + 500]
        existing = {
            row.external_id: (row, mask)
            for row, mask in db.execute(
                select(Review, ReviewMask)
                .outerjoin(ReviewMask, Review.id == ReviewMask.review_id)
                .where(Review.project_id == project_id, Review.external_id.in_(keys))
            )
        }
        for key in keys:
            item = unique[key]
            nickname = (item.nickname or "").strip()
            if key not in existing:
                fields = item.model_dump(exclude={"external_id"})
                review = Review(project_id=project_id, external_id=key, **fields)
                db.add(review)
                if nickname:
                    db.flush()
                    register_nickname(db, review, nickname)
                counts.imported += 1
                continue
            review, mask = existing[key]
            fields = item.model_dump(exclude={"external_id"}, exclude_unset=True)
            content_changed = (review.title, review.text) != (
                fields.get("title", review.title),
                item.text,
            )
            if mask and content_changed and not nickname:
                # Offsets cannot be safely rebuilt without the original alias.
                counts.skipped += 1
                continue
            try:
                before = fingerprint(model_input(review, mask))
            except StaleMask:
                if not nickname:
                    counts.skipped += 1
                    continue
                before = None
            raw_before = fingerprint(review)
            changed = any(
                getattr(review, name) != value for name, value in fields.items()
            )
            for name, value in fields.items():
                setattr(review, name, value)
            if nickname:
                register_nickname(db, review, nickname)
                db.flush()
                mask = db.get(ReviewMask, review.id, populate_existing=True)
            elif mask and raw_before == mask.digest:
                mask.digest = fingerprint(
                    review
                )  # Same text and spans, possibly a new rating.
            input_changed = before != fingerprint(model_input(review, mask))
            if input_changed:
                review.status = "Imported"
            if changed or input_changed:
                counts.updated += 1
            else:
                counts.skipped += 1
    return counts
