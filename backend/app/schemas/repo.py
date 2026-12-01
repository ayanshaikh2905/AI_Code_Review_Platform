from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.repository import RepoStatus


class RepositoryImport(BaseModel):
    github_repo_id: int = Field(..., gt=0)
    name: str = Field(..., min_length=1, max_length=255)
    full_name: str = Field(..., pattern=r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$", max_length=255)
    clone_url: str = Field(..., max_length=512)
    default_branch: str = Field("main", max_length=100)
    is_private: bool = False
    language: str | None = Field(default=None, max_length=100)
    description: str | None = None


class RepositoryUpdate(BaseModel):
    auto_review_enabled: bool | None = None
    post_inline_comments: bool | None = None
    status: RepoStatus | None = None


class RepositoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    github_repo_id: int
    name: str
    full_name: str
    clone_url: str
    default_branch: str
    is_private: bool
    language: str | None = None
    description: str | None = None
    status: RepoStatus
    auto_review_enabled: bool
    post_inline_comments: bool
    owner_id: str
    org_id: str | None = None
    created_at: datetime
    updated_at: datetime


class GitHubRepositorySummary(BaseModel):
    github_repo_id: int
    name: str
    full_name: str
    clone_url: str
    default_branch: str
    is_private: bool
    language: str | None = None
    description: str | None = None
    is_connected: bool
