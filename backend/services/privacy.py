"""An import hook for nickname masking without duplicating personal information."""

import hashlib
import json
import re
import unicodedata

from ..schemas import Review


def fingerprint(review):
    # Only fields consumed by the analyzer. Status, source links and dates are mutable.
    payload = json.dumps([review.rating, review.title, review.text], ensure_ascii=False)
    return hashlib.sha256(payload.encode()).hexdigest()


def normalize(text):
    text = unicodedata.normalize("NFKC", text)
    return re.sub(r"[\u200b-\u200f\ufeff]", "", text)


def alias_pattern(nickname):
    name = normalize(nickname or "").strip().lstrip("@").strip()
    if name:
        return re.compile(
            r"(?<!\w)@?" + re.escape(name) + r"(?!\w)(?:[.-]\w+)*", re.IGNORECASE
        )
    return None


# Strip known contact formats before handling nicknames embedded in free text.
def _contacts(text: str) -> str:
    text = normalize(text)
    text = re.sub(r"(?i)\b(?:(?:https?|ftp)://|www\.)[^\s<>]+", "[URL]", text)
    text = re.sub(r"[\w.+%-]+@[\w.-]+\.[^\W\d_]{2,}", "[EMAIL]", text)
    text = re.sub(
        r"(?i)(?<![\w@.])(?:[\w-]+\.)+[a-z]{2,}\b(?:[/?#][^\s<>]*)?", "[URL]", text
    )
    text = re.sub(r"(?<![\w.])(?:\d{1,3}\.){3}\d{1,3}(?![\w.])", "[IP]", text)
    text = re.sub(r"(?<!\w)\+?\(?(?:\d[ \t().-]*){9,}\d(?!\w)", "[PHONE]", text)
    text = re.sub(
        r"(?i)\b(phone|tel|mobile|call me)\s*[:=]?\s*\+?(?:\d[ ()-]*){6,}\d",
        "[PHONE]",
        text,
    )
    return text


def redact_personal_info(text: str, nickname: str | None = None) -> str:
    text = _contacts(text)
    pattern = alias_pattern(nickname)
    if pattern:
        text = pattern.sub("[NICKNAME]", text)
    text = re.sub(
        r"(?i)\b(?:user(?:name)?|nickname|reviewer)\s*[:=]\s*(?:\[NICKNAME\]|@?[\w.-]+)",
        "[NICKNAME]",
        text,
    )
    text = re.sub(r"(?<!\w)@[\w-]+(?:\.[\w-]+)*", "[NICKNAME]", text)
    return text


def register_nickname(db, review, nickname):
    """Call inside the import transaction after flush, on every insert or edit."""
    from ..models import ReviewMask

    if review.id is None:
        raise ValueError("Flush the review before registering its nickname")
    pattern = alias_pattern(nickname)
    fields = (_contacts(review.title), _contacts(review.text))
    spans = [
        [match.span() for match in pattern.finditer(text)] if pattern else []
        for text in fields
    ]
    db.merge(
        ReviewMask(
            review_id=review.id, digest=fingerprint(review), spans=json.dumps(spans)
        )
    )


class StaleMask(ValueError):
    """The stored nickname offsets no longer describe this input."""


def model_input(row, mask):
    review = Review.model_validate(row)
    if mask is None:
        return review
    if mask.digest != fingerprint(row):
        raise StaleMask("Refresh nickname masking after editing this review")
    updates = {}
    for field, spans in zip(("title", "text"), json.loads(mask.spans), strict=True):
        text = _contacts(getattr(row, field))
        for start, end in reversed(spans):
            text = text[:start] + "[NICKNAME]" + text[end:]
        updates[field] = text
    return review.model_copy(update=updates)
