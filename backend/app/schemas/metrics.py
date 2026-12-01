from datetime import date

from pydantic import BaseModel


class MetricSummaryResponse(BaseModel):
    total_repositories: int
    total_pull_requests: int
    total_reviews: int
    average_overall_score: float | None
    average_security_score: float | None
    average_performance_score: float | None
    total_technical_debt_hours: float
    critical_findings_count: int


class TrendPoint(BaseModel):
    day: date
    reviews: int
    average_overall_score: float | None
    average_security_score: float | None
    technical_debt_hours: float


class SystemInfoResponse(BaseModel):
    version: str
    environment: str
    llm_provider: str
    llm_model: str
    github_oauth_enabled: bool
    webhooks_enabled: bool
