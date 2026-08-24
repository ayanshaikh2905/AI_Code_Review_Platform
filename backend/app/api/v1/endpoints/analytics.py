from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import func

from app.core.database import get_db
from app.deps import get_current_user_id
from app.models.repository import Repository
from app.models.pull_request import PullRequest
from app.models.review import Review
from app.schemas.metrics import MetricSummaryResponse, FileHotspotResponse

router = APIRouter()


@router.get("/dashboard", response_model=MetricSummaryResponse)
async def get_analytics_dashboard_summary(
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Retrieve aggregated platform metrics and quality scores for dashboard."""
    # Count connected repos
    repos_res = await db.execute(select(func.count(Repository.id)).where(Repository.owner_id == current_user_id))
    total_repos = repos_res.scalar() or 0

    # Count total PRs
    prs_res = await db.execute(select(func.count(PullRequest.id)))
    total_prs = prs_res.scalar() or 0

    # Count total reviews & average scores
    reviews_res = await db.execute(
        select(
            func.count(Review.id),
            func.avg(Review.overall_score),
            func.avg(Review.security_score),
            func.avg(Review.performance_score),
            func.sum(Review.technical_debt_hours),
        )
    )
    row = reviews_res.first()
    total_reviews = row[0] or 0
    avg_overall = round(float(row[1] or 0.0), 1)
    avg_sec = round(float(row[2] or 0.0), 1)
    avg_perf = round(float(row[3] or 0.0), 1)
    tech_debt = round(float(row[4] or 0.0), 1)

    return MetricSummaryResponse(
        total_repositories=total_repos,
        total_pull_requests=total_prs,
        total_reviews=total_reviews,
        average_overall_score=avg_overall,
        average_security_score=avg_sec,
        average_performance_score=avg_perf,
        total_technical_debt_hours=tech_debt,
        critical_vulnerabilities_count=0,
    )
