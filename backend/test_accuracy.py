
from .database import get_saved_analyses


TARGET_ACCURACY = 85.0


# Expected labels for the synthetic dataset
EXPECTED_GROUPS = [
    (
        range(1, 6),
        "Crash/Bug",
        "Negative",
        ["settings"],
        ["crash", "initialization", "error"]
    ),
    (
        range(6, 10),
        "Billing/Subscription",
        "Negative",
        ["duplicate", "twice", "double"],
        ["payment", "billing", "charge"]
    ),
    (
        range(10, 14),
        "UX/UI",
        "Negative",
        ["navigation", "menu"],
        ["confusing", "unintuitive", "difficult"]
    ),
    (
        range(14, 17),
        "Feature Request",
        "Positive",
        ["dark mode", "night mode", "dark theme"],
        ["request", "feature", "option"]
    ),
    (
        range(17, 19),
        "Other",
        "Positive",
        ["no issue reported"],
        ["no issue reported"]
    ),
    (
        [19],
        "Crash/Bug",
        "Negative",
        ["login", "authentication"],
        ["error", "failure", "problem"]
    ),
    (
        [20],
        "Crash/Bug",
        "Negative",
        ["notification"],
        ["failure", "delivery", "issue"]
    )
]


def build_expected_results():

    expected = {}

    for group in EXPECTED_GROUPS:

        ids, category, sentiment, keywords1, keywords2 = group

        for review_id in ids:

            expected[review_id] = {
                "category": category,
                "sentiment": sentiment,
                "keywords1": keywords1,
                "keywords2": keywords2
            }

    return expected


def check_root_cause(root_cause, expected):

    text = root_cause.lower()

    first_match = any(
        keyword in text
        for keyword in expected["keywords1"]
    )

    second_match = any(
        keyword in text
        for keyword in expected["keywords2"]
    )

    return first_match and second_match


def check_score(analysis):

    if not -1 <= analysis.score <= 1:
        return False

    if analysis.sentiment == "Positive":
        return analysis.score > 0

    if analysis.sentiment == "Negative":
        return analysis.score < 0

    if analysis.sentiment == "Neutral":
        return analysis.score == 0

    return False


def run_accuracy_test():

    print("\n=== REVIEWPULSE ACCURACY TEST ===\n")

    expected_results = build_expected_results()

    analyses = get_saved_analyses()

    analysis_map = {
        analysis.review_id: analysis
        for analysis in analyses
    }

    total = len(expected_results)

    category_correct = 0
    sentiment_correct = 0
    root_cause_correct = 0
    score_correct = 0
    complete_count = 0

    for review_id, expected in expected_results.items():

        analysis = analysis_map.get(review_id)

        if analysis is None:

            print(f"Review {review_id}: MISSING")
            continue

        complete_count += 1

        category_ok = (
            analysis.category == expected["category"]
        )

        sentiment_ok = (
            analysis.sentiment == expected["sentiment"]
        )

        root_cause_ok = check_root_cause(
            analysis.root_cause,
            expected
        )

        score_ok = check_score(analysis)

        category_correct += int(category_ok)
        sentiment_correct += int(sentiment_ok)
        root_cause_correct += int(root_cause_ok)
        score_correct += int(score_ok)

        passed = all([
            category_ok,
            sentiment_ok,
            root_cause_ok,
            score_ok
        ])

        print(
            f"Review {review_id}: "
            f"{'PASS' if passed else 'FAIL'}"
        )

        if not passed:

            print(f"  Category: {category_ok}")
            print(f"  Sentiment: {sentiment_ok}")
            print(f"  Root cause: {root_cause_ok}")
            print(f"  Score: {score_ok}")

    category_accuracy = category_correct / total * 100
    sentiment_accuracy = sentiment_correct / total * 100
    root_cause_accuracy = root_cause_correct / total * 100
    score_accuracy = score_correct / total * 100
    completeness = complete_count / total * 100

    print("\n=== ACCURACY RESULTS ===")

    print(f"Total reviews: {total}")
    print(f"Available analyses: {complete_count}")

    print(f"Category accuracy: {category_accuracy:.2f}%")
    print(f"Sentiment accuracy: {sentiment_accuracy:.2f}%")
    print(f"Root cause keyword match: {root_cause_accuracy:.2f}%")
    print(f"Score consistency: {score_accuracy:.2f}%")
    print(f"Analysis completeness: {completeness:.2f}%")

    print("\n=== REQUIREMENT CHECK ===")

    print(f"Target: {TARGET_ACCURACY:.2f}%")
    print(f"Actual keyword match: {root_cause_accuracy:.2f}%")

    passed = (
        root_cause_accuracy >= TARGET_ACCURACY
        and complete_count == total
    )

    print(
        "Keyword-based target:",
        "PASS" if passed else "FAIL"
    )

    print("\n=== ACCURACY TEST COMPLETED ===")

    return passed


if __name__ == "__main__":

    raise SystemExit(
        0 if run_accuracy_test() else 1
    )
