from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.pull_request import PRState


class PullRequestResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    repository_id: str
    github_pr_number: int
    github_pr_id: int
    title: str
    description: str | None = None
    author_github_username: str
    author_avatar_url: str | None = None
    state: PRState
    head_branch: str
    base_branch: str
    head_sha: str
    base_sha: str
    additions: int
    deletions: int
    changed_files: int
    diff_url: str | None = None
    created_at: datetime
    updated_at: datetime


class PullRequestDetailResponse(PullRequestResponse):
    repository_full_name: str | None = None
    diff_content: str | None = None
    diff_error: str | None = None
