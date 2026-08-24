from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, ConfigDict
from app.models.pull_request import PRState


class PullRequestResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    repository_id: str
    github_pr_number: int
    github_pr_id: int
    title: str
    description: Optional[str] = None
    author_github_username: str
    author_avatar_url: Optional[str] = None
    state: PRState
    head_branch: str
    base_branch: str
    head_sha: str
    base_sha: str
    additions: int
    deletions: int
    changed_files: int
    diff_url: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class PullRequestDetailResponse(PullRequestResponse):
    diff_content: Optional[str] = None
