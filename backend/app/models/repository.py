import enum
import uuid
from datetime import UTC, datetime
from typing import Optional

from sqlalchemy import BigInteger, Boolean, DateTime, Enum, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class RepoStatus(enum.StrEnum):
    ACTIVE = "active"
    SYNCING = "syncing"
    INDEXING = "indexing"
    INACTIVE = "inactive"


class Repository(Base):
    __tablename__ = "repositories"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    github_repo_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)  # e.g., "owner/repo"
    clone_url: Mapped[str] = mapped_column(String(512), nullable=False)
    default_branch: Mapped[str] = mapped_column(String(100), default="main", nullable=False)
    is_private: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    language: Mapped[str | None] = mapped_column(String(100), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    webhook_secret: Mapped[str | None] = mapped_column(String(255), nullable=True)
    status: Mapped[RepoStatus] = mapped_column(Enum(RepoStatus), default=RepoStatus.ACTIVE, nullable=False)

    # Automatic review settings
    auto_review_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    post_inline_comments: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    owner_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    org_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("organizations.id", ondelete="SET NULL"), nullable=True, index=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), onupdate=lambda: datetime.now(UTC), nullable=False
    )

    # Relationships
    owner: Mapped["User"] = relationship("User", back_populates="repositories")
    organization: Mapped[Optional["Organization"]] = relationship("Organization", back_populates="repositories")
    pull_requests: Mapped[list["PullRequest"]] = relationship(
        "PullRequest", back_populates="repository", cascade="all, delete-orphan"
    )
    embeddings: Mapped[list["CodeEmbedding"]] = relationship(
        "CodeEmbedding", back_populates="repository", cascade="all, delete-orphan"
    )
    metrics: Mapped[list["CodeMetrics"]] = relationship(
        "CodeMetrics", back_populates="repository", cascade="all, delete-orphan"
    )
