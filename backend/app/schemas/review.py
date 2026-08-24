from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, ConfigDict
from app.models.review import ReviewStatus, RiskLevel, SuggestionCategory, SuggestionSeverity


class ReviewCommentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    review_id: str
    file_path: str
    line_number: Optional[int] = None
    side: str
    category: SuggestionCategory
    severity: SuggestionSeverity
    title: str
    comment_body: str
    code_snippet: Optional[str] = None
    suggested_fix: Optional[str] = None
    github_comment_id: Optional[int] = None
    is_posted_to_github: bool
    created_at: datetime


class ReviewResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    pull_request_id: str
    status: ReviewStatus
    commit_sha: str
    overall_score: Optional[float] = None
    security_score: Optional[float] = None
    performance_score: Optional[float] = None
    maintainability_score: Optional[float] = None
    technical_debt_hours: Optional[float] = None
    risk_level: RiskLevel
    executive_summary: Optional[str] = None
    breaking_changes: Optional[Dict[str, Any]] = None
    ai_model_used: Optional[str] = None
    execution_time_seconds: Optional[float] = None
    error_message: Optional[str] = None
    created_at: datetime
    completed_at: Optional[datetime] = None
    comments: List[ReviewCommentResponse] = []


class ReviewTriggerRequest(BaseModel):
    pull_request_id: str
