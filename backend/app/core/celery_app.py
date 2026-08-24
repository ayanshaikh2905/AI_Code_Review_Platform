from celery import Celery
from app.core.config import settings

celery_app = Celery(
    "ai_code_review_worker",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,  # 30 minute timeout for long repository analysis tasks
    worker_prefetch_multiplier=1,
)

# Autodiscover background tasks from app.workers.tasks package
celery_app.autodiscover_tasks(["app.workers.tasks"])
