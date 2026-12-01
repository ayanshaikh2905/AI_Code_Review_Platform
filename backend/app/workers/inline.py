"""In-process review execution for single-service deployments (REVIEW_EXECUTION_MODE=inline).

Reviews run as asyncio tasks on the API's own event loop. This avoids needing a separate Celery
worker (e.g. on Render's free tier) at the cost of durability: a restart interrupts running reviews,
which `fail_interrupted_reviews` marks as failed on the next startup so users can re-run them.
"""

import asyncio

from sqlalchemy import update

from app.ai_engine.analyzer import AICodeReviewAnalyzer
from app.core.database import AsyncSessionLocal
from app.core.logging import logger
from app.models.review import Review, ReviewStatus

# Small instances have little memory/CPU; don't run many LLM reviews at once.
_MAX_CONCURRENT_REVIEWS = 2
_running: set[asyncio.Task] = set()  # strong references so tasks aren't garbage-collected mid-run
_semaphore: asyncio.Semaphore | None = None


async def _run(review_id: str) -> None:
    global _semaphore
    _semaphore = _semaphore or asyncio.Semaphore(_MAX_CONCURRENT_REVIEWS)
    async with _semaphore:
        try:
            async with AsyncSessionLocal() as session:
                await AICodeReviewAnalyzer(session).run_review(review_id)
        except Exception:  # the analyzer has already recorded the failure on the review row
            logger.exception("inline_review_crashed", review_id=review_id)


def schedule_inline_review(review_id: str) -> None:
    task = asyncio.create_task(_run(review_id), name=f"review:{review_id}")
    _running.add(task)
    task.add_done_callback(_running.discard)


async def fail_interrupted_reviews() -> int:
    """Mark reviews left pending/in-progress by a previous process as failed."""
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            update(Review)
            .where(Review.status.in_((ReviewStatus.PENDING, ReviewStatus.IN_PROGRESS)))
            .values(
                status=ReviewStatus.FAILED, error_message="Interrupted by a server restart. Please re-run the review."
            )
        )
        await session.commit()
        return result.rowcount or 0
