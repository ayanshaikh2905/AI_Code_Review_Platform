from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.review import ReviewStatus, RiskLevel, SuggestionCategory, SuggestionSeverity


class ReviewCommentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    review_id: str
    file_path: str
    line_number: int | None = None
    side: str
    category: SuggestionCategory
    severity: SuggestionSeverity
    title: str
    comment_body: str
    code_snippet: str | None = None
    suggested_fix: str | None = None
    github_comment_id: int | None = None
    is_posted_to_github: bool
    created_at: datetime


class ReviewResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    pull_request_id: str
    status: ReviewStatus
    commit_sha: str
    overall_score: float | None = None
    security_score: float | None = None
    performance_score: float | None = None
    maintainability_score: float | None = None
    technical_debt_hours: float | None = None
    risk_level: RiskLevel
    executive_summary: str | None = None
    breaking_changes: list[str] | None = None
    ai_model_used: str | None = None
    execution_time_seconds: float | None = None
    error_message: str | None = None
    created_at: datetime
    completed_at: datetime | None = None
    comments: list[ReviewCommentResponse] = Field(default_factory=list)


class ReviewTriggerRequest(BaseModel):
    pull_request_id: str = Field(..., min_length=1, max_length=36)


class ReviewTriggerResponse(BaseModel):
    review_id: str
    pull_request_id: str
    status: ReviewStatus
