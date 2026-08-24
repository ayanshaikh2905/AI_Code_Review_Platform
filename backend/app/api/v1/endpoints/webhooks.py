from fastapi import APIRouter, Request, Header, HTTPException, status, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.config import settings
from app.services.github_service import GitHubService
from app.repositories.repo_repository import RepositoryRepository
from app.workers.tasks.sync_tasks import process_github_pull_request_event

router = APIRouter()


@router.post("/github")
async def github_webhook_receiver(
    request: Request,
    x_github_event: str = Header(..., alias="X-GitHub-Event"),
    x_hub_signature_256: str = Header(None, alias="X-Hub-Signature-256"),
    db: AsyncSession = Depends(get_db),
):
    """Receive and validate incoming webhook events from GitHub."""
    body_bytes = await request.body()
    
    # Verify HMAC Signature if secret configured
    if settings.GITHUB_WEBHOOK_SECRET and settings.GITHUB_WEBHOOK_SECRET != "mock_github_webhook_secret":
        is_valid = GitHubService.verify_webhook_signature(body_bytes, x_hub_signature_256, settings.GITHUB_WEBHOOK_SECRET)
        if not is_valid:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid webhook signature")

    payload = await request.json()

    if x_github_event == "pull_request":
        action = payload.get("action")
        pr_number = payload.get("number")
        repo_data = payload.get("repository", {})
        repo_full_name = repo_data.get("full_name")

        if action in ["opened", "synchronize", "reopened"] and repo_full_name and pr_number:
            # Check if repository is registered in DB
            repo_repo = RepositoryRepository(db)
            db_repo = await repo_repo.get_by_full_name(repo_full_name)
            if db_repo and db_repo.auto_review_enabled:
                # Dispatch background task queue
                process_github_pull_request_event.delay(
                    repo_full_name=repo_full_name,
                    pr_number=pr_number,
                    action=action,
                )
                return {"status": "event_queued", "repo": repo_full_name, "pr_number": pr_number, "action": action}

    return {"status": "event_received", "event": x_github_event}
