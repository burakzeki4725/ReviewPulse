"""Evidence labels shared by parsing, clustering and task generation."""

NO_ISSUE = "No issue reported"
INSUFFICIENT = "Not enough information"


def canonical_cause(text: str) -> str:
    cleaned = " ".join(text.split()).rstrip(".!?").casefold()
    for label in (NO_ISSUE, INSUFFICIENT):
        if cleaned == label.casefold():
            return label
    return text.strip()


def has_evidence(text: str) -> bool:
    return canonical_cause(text) not in ("", NO_ISSUE, INSUFFICIENT)
