from typing import Literal
from pydantic import AliasChoices, BaseModel, Field

Category = Literal[
    "Crash/Bug", "UX/UI", "Billing/Subscription", "Feature Request", "Other"
]
Status = Literal["To Do", "In Progress", "Resolved"]


class Review(BaseModel):
    id: int
    rating: int = Field(ge=1, le=5)
    title: str = ""
    text: str = Field(min_length=1)
    date: str
    app_version: str = ""
    country: str = ""
    source: str = "sample"
    # Import-only metadata for redaction. Never serialize it to clients.
    reviewer_nickname: str | None = Field(
        default=None,
        exclude=True,
        repr=False,
        validation_alias=AliasChoices(
            "reviewer_nickname", "nickname", "userName"
        ),
    )


class Analysis(BaseModel):
    review_id: int
    category: Category
    sentiment: Literal["Positive", "Neutral", "Negative"]
    score: float = Field(ge=-1, le=1)
    root_cause: str = Field(max_length=200)


class Task(BaseModel):
    id: int
    title: str
    description: str = ""
    category: Category
    priority: Literal["Critical", "Moderate", "Low"]
    status: Status = "To Do"
    review_ids: list[int] = Field(default_factory=list)
    assignee_id: int | None = None
    due_date: str | None = None


class TaskMove(BaseModel):
    status: Status


class PendingState(BaseModel):
    status: Literal["Pending analysis", "idle"]
    pending_review_ids: list[int]


class AnalysisSummary(BaseModel):
    status: Literal["success"]
    total_reviews: int
    total_analyses: int
    total_clusters: int
    total_tasks: int
    analyses: list[Analysis]
    clusters: list[list[int]]
    tasks: list[Task]
