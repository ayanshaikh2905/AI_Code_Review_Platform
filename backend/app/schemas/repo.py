from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, ConfigDict
from app.models.repository import RepoStatus


class RepositoryImport(BaseModel):
    github_repo_id: int
    name: str
    full_name: str
    clone_url: str
    default_branch: str = "main"
    is_private: bool = False
    language: Optional[str] = None
    description: Optional[str] = None


class RepositoryUpdate(BaseModel):
    auto_review_enabled: Optional[bool] = None
    post_inline_comments: Optional[bool] = None
    status: Optional[RepoStatus] = None


class RepositoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    github_repo_id: int
    name: str
    full_name: str
    clone_url: str
    default_branch: str
    is_private: bool
    language: Optional[str] = None
    description: Optional[str] = None
    status: RepoStatus
    auto_review_enabled: bool
    post_inline_comments: bool
    owner_id: str
    org_id: Optional[str] = None
    created_at: datetime
    updated_at: datetime
