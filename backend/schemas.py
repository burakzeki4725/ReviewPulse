import re
from datetime import date, datetime, timezone
from typing import Annotated, Literal

from pydantic import (
    AliasChoices,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
)

Category = Literal[
    "Crash/Bug", "UX/UI", "Billing/Subscription", "Feature Request", "Other"
]
Status = Literal["To Do", "In Progress", "Resolved"]
ReviewStatus = Literal["Imported", "Analysing", "Pending analysis", "Analysed"]
SentimentLabel = Literal["Positive", "Neutral", "Negative"]
Priority = Literal["Critical", "Moderate", "Low"]
MemberRole = Literal["Owner", "Developer"]


# --- Accounts & Projects (D3 SDD 3.2.1 / D2 SRS US-01..US-03) ---


class UserCreate(BaseModel):
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=8, max_length=72, repr=False)

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: str) -> str:
        v = v.strip().lower()
        if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", v):
            raise ValueError("Invalid email address format")
        return v

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, v: str) -> str:
        if len(v.encode()) > 72:
            raise ValueError("Password must fit in 72 UTF-8 bytes")
        # SRS NFR-11: at least 8 chars, at least one letter and one digit
        if not re.search(r"[A-Za-z]", v) or not re.search(r"\d", v):
            raise ValueError("Password must contain at least one letter and one digit")
        return v


class LoginRequest(BaseModel):
    email: str = Field(max_length=255)
    password: str = Field(max_length=72, repr=False)

    @field_validator("password")
    @classmethod
    def check_length(cls, v):
        if len(v.encode()) > 72:
            raise ValueError("Password must fit in 72 UTF-8 bytes")
        return v


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    active: bool = True
    is_admin: bool = False


ProjectName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)
]


class ProjectCreate(BaseModel):
    name: ProjectName
    app_id: str = Field(min_length=1, max_length=64)
    auto_import: bool = True


class ProjectUpdate(BaseModel):
    name: ProjectName | None = None
    auto_import: bool | None = None


class ProjectOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    app_id: str
    auto_import: bool = True


class ProjectMemberCreate(BaseModel):
    email: str
    role: MemberRole = "Developer"


class ProjectMemberOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: int
    project_id: int
    role: MemberRole


# --- Reviews & AI Analysis (D3 SDD 3.2.2 / D2 SRS US-04..US-12) ---


class ReviewCreate(BaseModel):
    rating: int = Field(ge=1, le=5)
    title: str = ""
    text: str = Field(min_length=1)
    date: str
    app_version: str = ""
    country: str = ""
    source: str = "sample"
    external_id: str | None = None


class Review(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int = 1
    cluster_id: int | None = None
    rating: int = Field(ge=1, le=5)
    title: str = ""
    text: str = Field(min_length=1)
    date: str
    app_version: str = ""
    country: str = ""
    source: str = "sample"
    status: ReviewStatus = "Imported"
    # Import-only metadata for redaction. Never serialize it to clients.
    reviewer_nickname: str | None = Field(
        default=None,
        exclude=True,
        repr=False,
        validation_alias=AliasChoices("reviewer_nickname", "nickname", "userName"),
    )


class Analysis(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int | None = None
    review_id: int
    category: Category
    sentiment: SentimentLabel
    score: float = Field(ge=-1.0, le=1.0)
    root_cause: str = Field(max_length=200)
    user_edited: bool = False


class AnalysisCategoryUpdate(BaseModel):
    category: Category


# --- Clusters & Kanban Tasks (D3 SDD 3.2.3 / D2 SRS US-13..US-19) ---


class ClusterOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    title: str
    review_ids: list[int] = Field(default_factory=list)


def _valid_due_date(value):
    if value is None:
        return None
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        raise ValueError("Use a due date in YYYY-MM-DD format")
    return date.fromisoformat(value).isoformat()


class TaskCreate(BaseModel):
    review_ids: list[int] = Field(default_factory=list, strict=True)

    @field_validator("review_ids", mode="before")
    @classmethod
    def validate_links(cls, ids):
        if (
            not isinstance(ids, list)
            or any(type(i) is not int or i <= 0 for i in ids)
            or len(set(ids)) != len(ids)
        ):
            raise ValueError("Distinct positive review IDs required")
        return ids

    title: str = Field(min_length=1, max_length=200)
    description: str = ""
    category: Category = "Other"
    priority: Priority = "Moderate"
    status: Status = "To Do"
    assignee_id: int | None = None
    due_date: str | None = None
    _validate_due_date = field_validator("due_date")(_valid_due_date)


class TaskUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    category: Category | None = None
    priority: Priority | None = None
    status: Status | None = None
    assignee_id: int | None = None
    due_date: str | None = None
    _validate_due_date = field_validator("due_date")(_valid_due_date)


class Task(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int = 1
    cluster_id: int | None = None
    title: str = Field(validation_alias=AliasChoices("display_title", "title"))
    description: str = Field(
        default="", validation_alias=AliasChoices("display_description", "description")
    )
    category: Category = Field(
        validation_alias=AliasChoices("display_category", "category")
    )
    priority: Priority = Field(
        validation_alias=AliasChoices("display_priority", "priority")
    )
    status: Status = "To Do"
    review_ids: list[int] = Field(default_factory=list)
    assignee_id: int | None = None
    due_date: str | None = None
    is_overdue: bool = False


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


class ProjectMemberDetails(ProjectMemberOut):
    email: str
    active: bool


class JobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: int
    kind: Literal["sync", "full", "feed", "hourly"]
    status: Literal["queued", "running", "success", "pending", "failed"]
    created_at: str
    started_at: str | None
    finished_at: str | None
    imported: int
    updated: int
    skipped: int
    processed: int
    error: str | None
    feed_error: str | None


class JobAccepted(BaseModel):
    job_id: str


class UploadAccepted(JobAccepted):
    imported: int
    updated: int
    skipped: int


class TaskNoteCreate(BaseModel):
    text: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)
    ]

    @field_validator("text")
    @classmethod
    def valid_text(cls, value):
        if "\x00" in value:
            raise ValueError("A note cannot contain null characters")
        return value


class TaskNoteOut(BaseModel):
    id: int
    author_email: str | None
    text: str
    created_at: datetime

    @field_validator("created_at")
    @classmethod
    def normalize_timestamp(cls, value):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
