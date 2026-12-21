import re
import math
from collections import Counter
from functools import lru_cache

from ..schemas import Analysis
from .evidence import has_evidence


SIMILARITY_THRESHOLD = 0.40


STOP_WORDS = {
    "a", "an", "the", "is", "are", "of",
    "in", "on", "to", "for", "and", "or",
    "with", "during", "may", "could",
    "possible", "potential", "likely",
    "app", "application"
}


# Normalize words with similar meanings
SYNONYMS = {
    "unintuitive": "confusing",
    "unclear": "confusing",
    "confused": "confusing",

    "layout": "design",
    "structure": "design",

    "crashes": "crash",
    "crashing": "crash",
    "crashed": "crash",

    "freezes": "freeze",
    "freezing": "freeze",
    "frozen": "freeze",

    "duplicate": "duplicate",
    "double": "duplicate",
    "duplicated": "duplicate",

    "authentication": "login",
    "signin": "login",

    "payments": "payment",
    "transactions": "transaction",
    "subscriptions": "subscription",

    "notifications": "notification",

    "requested": "request",
    "requests": "request",
    "requesting": "request",

    "features": "feature",
    "options": "option",

    "errors": "error",
    "failures": "failure",

    "settings": "settings",
    "menus": "menu"
}


def tokenize(text: str) -> Counter:

    text = re.sub(r"\b(?:sign|log)[ -]in\b", "login", text, flags=re.I)
    text = re.sub(r"\b(?:shuts? down|closes?) unexpectedly\b", "crash", text, flags=re.I)
    text = re.sub(r"\bcharged twice\b", "duplicate charge", text, flags=re.I)
    if re.search(r"\bnavigation menu\b", text, flags=re.I):
        text = re.sub(r"\bnavigation menu\b", "navigation", text, flags=re.I)
        text = re.sub(r"\b(?:hard to use|difficult|hard to find)\b", "confusing", text, flags=re.I)
    words = re.findall(
        r"[a-z0-9]+",
        text.lower()
    )

    normalized_words = [
        SYNONYMS.get(word, word)
        for word in words
        if word not in STOP_WORDS
    ]

    return Counter(normalized_words)


def cosine_similarity(
    text1: str,
    text2: str
) -> float:

    vector1 = tokenize(text1)
    vector2 = tokenize(text2)

    common_words = set(vector1) & set(vector2)

    dot_product = sum(
        vector1[word] * vector2[word]
        for word in common_words
    )

    norm1 = math.sqrt(
        sum(
            value ** 2
            for value in vector1.values()
        )
    )

    norm2 = math.sqrt(
        sum(
            value ** 2
            for value in vector2.values()
        )
    )

    if norm1 == 0 or norm2 == 0:
        return 0.0

    return dot_product / (norm1 * norm2)


def is_actionable(analysis: Analysis) -> bool:

    if not has_evidence(analysis.root_cause):
        return False

    if analysis.category == "Feature Request":
        return True

    if analysis.sentiment == "Negative":
        return True

    if analysis.category in (
        "Crash/Bug",
        "UX/UI",
        "Billing/Subscription"
    ):
        return True

    return False


def cluster_reviews(
    analyses: list[Analysis]
) -> list[list[int]]:

    clusters: list[list[Analysis]] = []
    # Scope the cache to this run so no review text survives between projects.
    similarity = lru_cache(maxsize=1024)(cosine_similarity)

    seen = set()
    for analysis in analyses:
        if analysis.review_id in seen or not is_actionable(analysis):
            continue
        seen.add(analysis.review_id)

        best_cluster = None
        best_score = SIMILARITY_THRESHOLD

        for cluster in clusters:

            # Different categories cannot be merged
            if cluster[0].category != analysis.category:
                continue

            similarities = [
                similarity(
                    analysis.root_cause,
                    member.root_cause
                )
                for member in cluster
            ]

            average_similarity = (
                sum(similarities) / len(similarities)
            )

            if average_similarity >= best_score:
                best_score = average_similarity
                best_cluster = cluster

        if best_cluster is not None:
            best_cluster.append(analysis)

        else:
            clusters.append([analysis])

    return [
        [
            analysis.review_id
            for analysis in cluster
        ]
        for cluster in clusters
    ]
