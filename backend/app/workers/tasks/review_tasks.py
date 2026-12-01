import asyncio

from app.ai_engine.analyzer import AICodeReviewAnalyzer
from app.core.celery_app import celery_app
from app.core.database import create_worker_sessionmaker
from app.core.logging import logger


async def _run_review(review_id: str) -> str:
    engine, session_factory = create_worker_sessionmaker()
    try:
        async with session_factory() as session:
            review = await AICodeReviewAnalyzer(session).run_review(review_id)
            return review.status.value
    finally:
        await engine.dispose()


@celery_app.task(name="reviews.run_ai_code_review", ignore_result=False)
def run_ai_code_review(review_id: str) -> str:
    """Execute a queued AI review. The Review row must already exist with status=PENDING."""
    logger.info("review_task_started", review_id=review_id)
    return asyncio.run(_run_review(review_id))
