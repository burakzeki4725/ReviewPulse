from datetime import date as dt_date
from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(
        String(255), unique=True, nullable=False, index=True
    )
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )

    memberships: Mapped[list["ProjectMember"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    assigned_tasks: Mapped[list["Task"]] = relationship(back_populates="assignee")


class Project(Base):
    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    app_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    auto_import: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )

    # SRS NFR-12: deleting a project cascades to members, reviews, clusters, and tasks
    members: Mapped[list["ProjectMember"]] = relationship(
        back_populates="project", cascade="all, delete-orphan", passive_deletes=True
    )
    reviews: Mapped[list["Review"]] = relationship(
        back_populates="project", cascade="all, delete-orphan", passive_deletes=True
    )
    clusters: Mapped[list["Cluster"]] = relationship(
        back_populates="project", cascade="all, delete-orphan", passive_deletes=True
    )
    tasks: Mapped[list["Task"]] = relationship(
        back_populates="project", cascade="all, delete-orphan", passive_deletes=True
    )


class ProjectMember(Base):
    __tablename__ = "project_members"

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), primary_key=True
    )
    role: Mapped[str] = mapped_column(String(20), default="Developer", nullable=False)

    __table_args__ = (
        CheckConstraint(
            "role IN ('Owner', 'Developer')", name="ck_project_member_role"
        ),
    )

    user: Mapped["User"] = relationship(back_populates="memberships")
    project: Mapped["Project"] = relationship(back_populates="members")


class Cluster(Base):
    __tablename__ = "clusters"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )

    project: Mapped["Project"] = relationship(back_populates="clusters")
    reviews: Mapped[list["Review"]] = relationship(back_populates="cluster")
    sources: Mapped[list["ClusterSource"]] = relationship(
        order_by="ClusterSource.position",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    task: Mapped["Task | None"] = relationship(back_populates="cluster", uselist=False)

    @property
    def review_ids(self) -> list[int]:
        if self.sources:
            return [
                link.review_id
                for link in self.sources
                if link.review is None or link.review.project_id == self.project_id
            ]
        return sorted(r.id for r in self.reviews if r.project_id == self.project_id)


class Review(Base):
    __tablename__ = "reviews"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    cluster_id: Mapped[int | None] = mapped_column(
        ForeignKey("clusters.id", ondelete="SET NULL"), nullable=True, index=True
    )
    external_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    rating: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    date: Mapped[str] = mapped_column(String(64), nullable=False)
    app_version: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    country: Mapped[str] = mapped_column(String(16), default="", nullable=False)
    source: Mapped[str] = mapped_column(String(32), default="sample", nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="Imported", nullable=False)

    __table_args__ = (
        CheckConstraint("rating >= 1 AND rating <= 5", name="ck_review_rating_range"),
        CheckConstraint(
            "status IN ('Imported', 'Analysing', 'Pending analysis', 'Analysed')",
            name="ck_review_status",
        ),
        # SRS FR-9: prevent storing duplicate reviews within the same project
        UniqueConstraint(
            "project_id", "external_id", name="uq_project_review_external_id"
        ),
    )

    project: Mapped["Project"] = relationship(back_populates="reviews")
    cluster: Mapped["Cluster | None"] = relationship(back_populates="reviews")
    analysis: Mapped["AnalysisResult | None"] = relationship(
        back_populates="review",
        uselist=False,
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class AnalysisResult(Base):
    __tablename__ = "analysis_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    review_id: Mapped[int] = mapped_column(
        ForeignKey("reviews.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    category: Mapped[str] = mapped_column(String(40), nullable=False)
    sentiment: Mapped[str] = mapped_column(String(20), nullable=False)
    score: Mapped[float] = mapped_column(Float, nullable=False)
    root_cause: Mapped[str] = mapped_column(String(200), nullable=False)
    user_edited: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    __table_args__ = (
        CheckConstraint(
            "category IN ('Crash/Bug', 'UX/UI', 'Billing/Subscription', "
            "'Feature Request', 'Other')",
            name="ck_analysis_category",
        ),
        CheckConstraint(
            "sentiment IN ('Positive', 'Neutral', 'Negative')",
            name="ck_analysis_sentiment",
        ),
        CheckConstraint(
            "score >= -1.0 AND score <= 1.0", name="ck_analysis_score_range"
        ),
    )

    review: Mapped["Review"] = relationship(back_populates="analysis")


class Task(Base):
    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # Nullable because manual tasks may have no cluster (D3 SDD Section 4)
    cluster_id: Mapped[int | None] = mapped_column(
        ForeignKey("clusters.id", ondelete="SET NULL"), nullable=True, index=True
    )
    assignee_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    category: Mapped[str] = mapped_column(String(40), nullable=False)
    priority: Mapped[str] = mapped_column(
        String(20), default="Moderate", nullable=False
    )
    status: Mapped[str] = mapped_column(String(20), default="To Do", nullable=False)
    due_date: Mapped[str | None] = mapped_column(String(32), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )

    __table_args__ = (
        CheckConstraint(
            "category IN ('Crash/Bug', 'UX/UI', 'Billing/Subscription', "
            "'Feature Request', 'Other')",
            name="ck_task_category",
        ),
        CheckConstraint(
            "priority IN ('Critical', 'Moderate', 'Low')",
            name="ck_task_priority",
        ),
        CheckConstraint(
            "status IN ('To Do', 'In Progress', 'Resolved')",
            name="ck_task_status",
        ),
    )

    project: Mapped["Project"] = relationship(back_populates="tasks")
    cluster: Mapped["Cluster | None"] = relationship(back_populates="task")
    assignee: Mapped["User | None"] = relationship(back_populates="assigned_tasks")
    customization: Mapped["TaskCustomization | None"] = relationship(
        lazy="joined", cascade="all, delete-orphan", passive_deletes=True
    )

    def _display(self, field):
        fields = self.customization.fields if self.customization else {}
        return fields.get(field, getattr(self, field))

    @property
    def display_title(self):
        return self._display("title")

    @property
    def display_description(self):
        return self._display("description")

    @property
    def display_category(self):
        return self._display("category")

    @property
    def display_priority(self):
        return self._display("priority")

    @property
    def review_ids(self) -> list[int]:
        if self.cluster is None:
            return []
        return (
            self.cluster.review_ids
            if self.cluster.project_id == self.project_id
            else []
        )

    @property
    def is_overdue(self) -> bool:
        if not self.due_date or self.status == "Resolved":
            return False
        try:
            due = dt_date.fromisoformat(self.due_date[:10])
            return due < dt_date.today()
        except ValueError:
            return False


class PendingAnalysis(Base):
    __tablename__ = "pending_analysis"
    review_id: Mapped[int] = mapped_column(
        ForeignKey("reviews.id", ondelete="CASCADE"), primary_key=True
    )
    snapshot: Mapped[str] = mapped_column(String(64), nullable=False)


class ClusterSource(Base):
    """Ordered evidence for a task, even after a review joins a later cluster."""

    __tablename__ = "cluster_sources"
    cluster_id: Mapped[int] = mapped_column(
        ForeignKey("clusters.id", ondelete="CASCADE"), primary_key=True
    )
    review_id: Mapped[int] = mapped_column(
        ForeignKey("reviews.id", ondelete="CASCADE"), primary_key=True
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    review: Mapped["Review"] = relationship(lazy="joined")


class LoginGuard(Base):
    __tablename__ = "login_guard"
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    failures: Mapped[int] = mapped_column(Integer, default=0)
    blocked_until: Mapped[int] = mapped_column(Integer, default=0)


class AnalysisVersion(Base):
    """Version of the model input that produced a successful result."""

    __tablename__ = "analysis_versions"
    review_id: Mapped[int] = mapped_column(
        ForeignKey("reviews.id", ondelete="CASCADE"), primary_key=True
    )
    digest: Mapped[str] = mapped_column(String(64), nullable=False)


class ReviewMask(Base):
    """Nickname locations only. Never persist the importer's alias here."""

    __tablename__ = "review_masks"
    review_id: Mapped[int] = mapped_column(
        ForeignKey("reviews.id", ondelete="CASCADE"), primary_key=True
    )
    digest: Mapped[str] = mapped_column(String(64), nullable=False)
    spans: Mapped[str] = mapped_column(Text, nullable=False)


class GeneratedTask(Base):
    """Identify AI cards whose evidence can be refreshed after a correction."""

    __tablename__ = "ai_generated_tasks"
    task_id: Mapped[int] = mapped_column(
        ForeignKey("tasks.id", ondelete="CASCADE"), primary_key=True
    )


class AnalysisJob(Base):
    __tablename__ = "analysis_jobs"
    __table_args__ = (
        UniqueConstraint(
            "project_id", "scheduled_hour", name="uq_analysis_job_scheduled_hour"
        ),
    )

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    kind: Mapped[str] = mapped_column(String(16), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    scheduled_hour: Mapped[str | None] = mapped_column(String(13), nullable=True)
    created_at: Mapped[str] = mapped_column(String(32), nullable=False)
    started_at: Mapped[str | None] = mapped_column(String(32), nullable=True)
    finished_at: Mapped[str | None] = mapped_column(String(32), nullable=True)
    processed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    imported: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    updated: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    skipped: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    error: Mapped[str | None] = mapped_column(String(255), nullable=True)
    feed_finished: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    feed_error: Mapped[str | None] = mapped_column(String(255), nullable=True)


class AppSetting(Base):
    __tablename__ = "app_settings"

    key: Mapped[str] = mapped_column(String(40), primary_key=True)
    value: Mapped[str] = mapped_column(Text, nullable=False)


class TaskCustomization(Base):
    __tablename__ = "task_customizations"

    task_id: Mapped[int] = mapped_column(
        ForeignKey("tasks.id", ondelete="CASCADE"), primary_key=True
    )
    manual: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    fields: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)


class DismissedTask(Base):
    __tablename__ = "dismissed_ai_tasks"

    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), primary_key=True
    )
    signature: Mapped[str] = mapped_column(String(64), primary_key=True)


class TaskNote(Base):
    __tablename__ = "task_notes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    task_id: Mapped[int] = mapped_column(
        ForeignKey("tasks.id", ondelete="CASCADE"), index=True
    )
    author_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL")
    )
    text: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )
