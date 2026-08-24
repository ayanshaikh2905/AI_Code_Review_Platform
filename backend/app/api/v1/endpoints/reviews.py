from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.deps import get_current_user_id
from app.models.review import Review, ReviewComment
from app.schemas.review import ReviewResponse, ReviewTriggerRequest
from app.ai_engine.analyzer import AICodeReviewAnalyzer
from app.workers.tasks.review_tasks import run_async_ai_code_review

router = APIRouter()


@router.post("/trigger", response_model=dict, status_code=status.HTTP_202_ACCEPTED)
async def trigger_ai_code_review(
    payload: ReviewTriggerRequest,
    current_user_id: str = Depends(get_current_user_id),
):
    """Trigger background AI Code Review on a Pull Request."""
    run_async_ai_code_review.delay(payload.pull_request_id)
    return {"status": "queued", "pull_request_id": payload.pull_request_id}


@router.get("/pr/{pr_id}", response_model=List[ReviewResponse])
async def get_pr_reviews(
    pr_id: str,
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Fetch review history and inline comments for a given Pull Request."""
    result = await db.execute(
        select(Review)
        .options(selectinload(Review.comments))
        .where(Review.pull_request_id == pr_id)
        .order_by(Review.created_at.desc())
    )
    return list(result.scalars().all())


@router.get("/{review_id}", response_model=ReviewResponse)
async def get_review_detail(
    review_id: str,
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Get detailed AI review by Review ID."""
    result = await db.execute(
        select(Review)
        .options(selectinload(Review.comments))
        .where(Review.id == review_id)
    )
    review = result.scalars().first()
    if not review:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Review not found")
    return review
