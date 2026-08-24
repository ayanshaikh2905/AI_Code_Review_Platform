from typing import List, Dict, Any, Optional
from pydantic import BaseModel


class MetricSummaryResponse(BaseModel):
    total_repositories: int
    total_pull_requests: int
    total_reviews: int
    average_overall_score: float
    average_security_score: float
    average_performance_score: float
    total_technical_debt_hours: float
    critical_vulnerabilities_count: int


class FileHotspotResponse(BaseModel):
    file_path: str
    repository_name: str
    lines_of_code: int
    cyclomatic_complexity: float
    maintainability_index: float
    vulnerabilities: int
