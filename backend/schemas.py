from typing import Literal
from pydantic import BaseModel, Field

Category = Literal['Crash/Bug','UX/UI','Billing/Subscription','Feature Request','Other']
Status = Literal['To Do','In Progress','Resolved']
class Review(BaseModel):
    id: int
    rating: int = Field(ge=1, le=5)
    title: str = ''
    text: str = Field(min_length=1)
    date: str
    app_version: str = ''
    country: str = ''
    source: str = 'sample'
class Analysis(BaseModel):
    review_id: int
    category: Category
    sentiment: Literal['Positive','Neutral','Negative']
    score: float = Field(ge=-1, le=1)
    root_cause: str = Field(max_length=200)
class Task(BaseModel):
    id: int
    title: str
    description: str = ''
    category: Category
    priority: Literal['Critical','Moderate','Low']
    status: Status = 'To Do'
    review_ids: list[int] = Field(default_factory=list)
    assignee_id: int | None = None
    due_date: str | None = None
class TaskMove(BaseModel):
    status: Status
