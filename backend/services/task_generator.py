from ..schemas import Review, Analysis, Task

def generate_tasks(reviews: list[Review], analyses: list[Analysis], clusters: list[list[int]]) -> list[Task]:
    """Eylül: minimum 3 reviews, severity based on size/rating/sentiment."""
    raise NotImplementedError
