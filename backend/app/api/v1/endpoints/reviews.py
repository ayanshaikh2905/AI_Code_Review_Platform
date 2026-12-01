from fastapi import APIRouter, status
from fastapi.responses import JSONResponse
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.core.exceptions import NotFoundError, ServiceUnavailableError
from app.core.logging import logger
from app.deps import CurrentUser, DbSession
from app.models.pull_request import PullRequest
from app.models.repository import Repository
from app.models.review import Review, ReviewStatus
from app.repositories.pr_repository import PullRequestRepository
from app.schemas.review import ReviewResponse, ReviewTriggerRequest, ReviewTriggerResponse
from app.workers.inline import schedule_inline_review
from app.workers.tasks.review_tasks import run_ai_code_review

router = APIRouter()

_ACTIVE = (ReviewStatus.PENDING, ReviewStatus.IN_PROGRESS)


@router.post(
    "/trigger",
    response_model=ReviewTriggerResponse,
    status_code=status.HTTP_202_ACCEPTED,
    responses={200: {"model": ReviewTriggerResponse, "description": "A review for this commit is already running"}},
)
async def trigger_ai_code_review(payload: ReviewTriggerRequest, user: CurrentUser, db: DbSession):
    """Queue an AI review for a pull request. Returns the existing review if one is already running
    for the same head commit, so repeated clicks don't spawn duplicate jobs."""
    pr = await PullRequestRepository(db).get_owned(payload.pull_request_id, user.id)
    if not pr:
        raise NotFoundError("Pull request not found")

    existing = (
        (
            await db.execute(
                select(Review).where(
                    Review.pull_request_id == pr.id, Review.commit_sha == pr.head_sha, Review.status.in_(_ACTIVE)
                )
            )
        )
        .scalars()
        .first()
    )
    if existing:
        body = ReviewTriggerResponse(review_id=existing.id, pull_request_id=pr.id, status=existing.status)
        return JSONResponse(status_code=status.HTTP_200_OK, content=body.model_dump(mode="json"))

    return await enqueue_review(db, pr)


async def enqueue_review(db, pr: PullRequest) -> ReviewTriggerResponse:
    """Create a PENDING review row, commit it, then hand it to the worker queue."""
    review = Review(pull_request_id=pr.id, commit_sha=pr.head_sha, status=ReviewStatus.PENDING)
    db.add(review)
    # Commit before enqueueing so the worker can always see the row it is asked to process.
    await db.commit()
    if settings.REVIEW_EXECUTION_MODE == "inline":
        schedule_inline_review(review.id)
        return ReviewTriggerResponse(review_id=review.id, pull_request_id=pr.id, status=review.status)
    try:
        run_ai_code_review.delay(review.id)
    except Exception as exc:  # broker down
        review.status = ReviewStatus.FAILED
        review.error_message = "Could not queue the review: background worker unavailable"
        await db.commit()
        logger.error("review_enqueue_failed", review_id=review.id, error=str(exc))
        raise ServiceUnavailableError("The review queue is unavailable. Please try again shortly.") from exc
    return ReviewTriggerResponse(review_id=review.id, pull_request_id=pr.id, status=review.status)


def _owned_reviews_query(user_id: str):
    return (
        select(Review)
        .join(PullRequest, PullRequest.id == Review.pull_request_id)
        .join(Repository, Repository.id == PullRequest.repository_id)
        .where(Repository.owner_id == user_id)
        .options(selectinload(Review.comments))
    )


@router.get("/pr/{pr_id}", response_model=list[ReviewResponse])
async def get_pr_reviews(pr_id: str, user: CurrentUser, db: DbSession):
    """Review history (newest first) with inline comments for a pull request."""
    if not await PullRequestRepository(db).get_owned(pr_id, user.id):
        raise NotFoundError("Pull request not found")
    result = await db.execute(
        _owned_reviews_query(user.id).where(Review.pull_request_id == pr_id).order_by(Review.created_at.desc())
    )
    return list(result.scalars().all())


@router.get("/{review_id}", response_model=ReviewResponse)
async def get_review_detail(review_id: str, user: CurrentUser, db: DbSession):
    result = await db.execute(_owned_reviews_query(user.id).where(Review.id == review_id))
    review = result.scalars().first()
    if not review:
        raise NotFoundError("Review not found")
    return review
