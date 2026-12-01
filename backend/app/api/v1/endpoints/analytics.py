from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Query
from sqlalchemy import func
from sqlalchemy.future import select

from app.core.config import settings
from app.deps import CurrentUser, DbSession
from app.models.pull_request import PullRequest
from app.models.repository import Repository
from app.models.review import Review, ReviewComment, ReviewStatus, SuggestionSeverity
from app.schemas.metrics import MetricSummaryResponse, SystemInfoResponse, TrendPoint

router = APIRouter()


def _round(value) -> float | None:
    return None if value is None else round(float(value), 1)


@router.get("/dashboard", response_model=MetricSummaryResponse)
async def get_dashboard_summary(user: CurrentUser, db: DbSession):
    """Aggregate quality metrics across the current user's repositories."""
    total_repos = await db.scalar(select(func.count(Repository.id)).where(Repository.owner_id == user.id)) or 0

    total_prs = (
        await db.scalar(
            select(func.count(PullRequest.id))
            .join(Repository, Repository.id == PullRequest.repository_id)
            .where(Repository.owner_id == user.id)
        )
        or 0
    )

    completed = (
        select(Review)
        .join(PullRequest, PullRequest.id == Review.pull_request_id)
        .join(Repository, Repository.id == PullRequest.repository_id)
        .where(Repository.owner_id == user.id, Review.status == ReviewStatus.COMPLETED)
        .subquery()
    )
    row = (
        await db.execute(
            select(
                func.count(completed.c.id),
                func.avg(completed.c.overall_score),
                func.avg(completed.c.security_score),
                func.avg(completed.c.performance_score),
                func.coalesce(func.sum(completed.c.technical_debt_hours), 0),
            )
        )
    ).one()

    critical = (
        await db.scalar(
            select(func.count(ReviewComment.id))
            .join(completed, completed.c.id == ReviewComment.review_id)
            .where(ReviewComment.severity == SuggestionSeverity.CRITICAL)
        )
        or 0
    )

    return MetricSummaryResponse(
        total_repositories=total_repos,
        total_pull_requests=total_prs,
        total_reviews=row[0] or 0,
        average_overall_score=_round(row[1]),
        average_security_score=_round(row[2]),
        average_performance_score=_round(row[3]),
        total_technical_debt_hours=_round(row[4]) or 0.0,
        critical_findings_count=critical,
    )


@router.get("/trends", response_model=list[TrendPoint])
async def get_quality_trends(user: CurrentUser, db: DbSession, days: Annotated[int, Query(ge=7, le=365)] = 30):
    """Daily review counts and average scores over the last `days` days."""
    since = datetime.now(UTC) - timedelta(days=days)
    # func.date() works on both PostgreSQL and SQLite (CAST AS DATE does not on SQLite).
    day = func.date(Review.completed_at).label("day")
    rows = await db.execute(
        select(
            day,
            func.count(Review.id),
            func.avg(Review.overall_score),
            func.avg(Review.security_score),
            func.coalesce(func.sum(Review.technical_debt_hours), 0),
        )
        .join(PullRequest, PullRequest.id == Review.pull_request_id)
        .join(Repository, Repository.id == PullRequest.repository_id)
        .where(
            Repository.owner_id == user.id,
            Review.status == ReviewStatus.COMPLETED,
            Review.completed_at >= since,
        )
        .group_by(day)
        .order_by(day)
    )
    return [
        TrendPoint(
            day=r[0],
            reviews=r[1],
            average_overall_score=_round(r[2]),
            average_security_score=_round(r[3]),
            technical_debt_hours=_round(r[4]) or 0.0,
        )
        for r in rows.all()
    ]


@router.get("/system", response_model=SystemInfoResponse)
async def get_system_info(_: CurrentUser):
    """Non-secret server configuration, so the UI can show which AI engine is active."""
    return SystemInfoResponse(
        version=settings.VERSION,
        environment=settings.ENVIRONMENT,
        llm_provider=settings.active_llm_provider,
        llm_model=settings.active_llm_model,
        github_oauth_enabled=settings.github_oauth_enabled,
        webhooks_enabled=bool(settings.GITHUB_WEBHOOK_SECRET),
    )
