import json

from backend.schemas import Review
from backend.services.review_analyzer import analyze_reviews


reviews = [
    Review(
        id=1,
        rating=1,
        title="App crash",
        text="The app crashes every time I open settings.",
        date="2026-12-10"
    ),
    Review(
        id=2,
        rating=2,
        title="Payment problem",
        text="I was charged twice for my subscription.",
        date="2026-12-10"
    ),
    Review(
        id=3,
        rating=4,
        title="Feature suggestion",
        text="I love the app but please add dark mode.",
        date="2026-12-10"
    )
]


if __name__ == "__main__":
    results = analyze_reviews(reviews)

    for result in results:
        print(json.dumps(
            result.model_dump(),
            indent=4
        ))