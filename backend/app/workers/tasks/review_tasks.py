import asyncio
from app.core.celery_app import celery_app
from app.core.database import AsyncSessionLocal
from app.core.logging import logger
from app.ai_engine.analyzer import AICodeReviewAnalyzer


@celery_app.task(name="app.workers.tasks.review_tasks.run_async_ai_code_review")
def run_async_ai_code_review(pull_request_id: str):
    """Celery async background task to run AI code review on target PR."""
    logger.info("celery_run_ai_review_started", pull_request_id=pull_request_id)
    
    async def _execute():
        async with AsyncSessionLocal() as session:
            analyzer = AICodeReviewAnalyzer(session)
            review = await analyzer.execute_pr_review(pull_request_id)
            await session.commit()
            return review.id

    loop = asyncio.get_event_loop()
    if loop.is_running():
        task = loop.create_task(_execute())
        return task
    else:
        return loop.run_until_complete(_execute())
