from app.core.celery_app import celery_app
from app.core.logging import logger


@celery_app.task(name="app.workers.tasks.sync_tasks.process_github_pull_request_event")
def process_github_pull_request_event(repo_full_name: str, pr_number: int, action: str):
    """Background worker task triggered on GitHub Webhook PR event."""
    logger.info(
        "processing_pr_event_task",
        repo=repo_full_name,
        pr_number=pr_number,
        action=action,
    )
    # Task placeholder that calls the AI review orchestrator task once Phase 6 is complete
    return {
        "status": "queued",
        "repo": repo_full_name,
        "pr_number": pr_number,
        "action": action,
    }
