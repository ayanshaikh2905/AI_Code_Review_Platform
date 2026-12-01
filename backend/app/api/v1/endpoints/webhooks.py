import json

from fastapi import APIRouter, Header, HTTPException, Request, status

from app.api.v1.endpoints.reviews import enqueue_review
from app.core.config import settings
from app.core.logging import logger
from app.deps import DbSession
from app.repositories.pr_repository import PullRequestRepository
from app.repositories.repo_repository import RepositoryRepository
from app.services.github_service import GitHubService
from app.services.pull_request_service import upsert_pull_request

router = APIRouter()

_REVIEW_ACTIONS = {"opened", "synchronize", "reopened", "ready_for_review"}
_SYNC_ACTIONS = _REVIEW_ACTIONS | {"closed", "edited"}


@router.post("/github", status_code=status.HTTP_202_ACCEPTED)
async def github_webhook_receiver(
    request: Request,
    db: DbSession,
    x_github_event: str = Header(..., alias="X-GitHub-Event"),
    x_hub_signature_256: str | None = Header(None, alias="X-Hub-Signature-256"),
    x_github_delivery: str | None = Header(None, alias="X-GitHub-Delivery"),
):
    """Receive GitHub webhooks. Every request must carry a valid HMAC-SHA256 signature."""
    if not settings.GITHUB_WEBHOOK_SECRET:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Webhooks are not configured on this server")

    body = await request.body()
    if not GitHubService.verify_webhook_signature(body, x_hub_signature_256, settings.GITHUB_WEBHOOK_SECRET):
        logger.warning("webhook_signature_invalid", delivery=x_github_delivery)
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid webhook signature")

    if x_github_event == "ping":
        return {"status": "pong"}
    if x_github_event != "pull_request":
        return {"status": "ignored", "event": x_github_event}

    try:
        payload = json.loads(body)
    except json.JSONDecodeError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Malformed JSON payload") from exc

    action = payload.get("action")
    gh_pr = payload.get("pull_request") or {}
    full_name = (payload.get("repository") or {}).get("full_name")
    if action not in _SYNC_ACTIONS or not gh_pr or not full_name:
        return {"status": "ignored", "action": action}

    repo = await RepositoryRepository(db).get_by_full_name(full_name)
    if not repo:
        return {"status": "ignored", "reason": "repository not connected"}

    pr = await upsert_pull_request(PullRequestRepository(db), repo, gh_pr)
    log = logger.bind(delivery=x_github_delivery, repo=full_name, pr_number=pr.github_pr_number, action=action)

    if action in _REVIEW_ACTIONS and repo.auto_review_enabled and not gh_pr.get("draft"):
        queued = await enqueue_review(db, pr)
        log.info("webhook_review_queued", review_id=queued.review_id)
        return {"status": "review_queued", "review_id": queued.review_id}

    log.info("webhook_pr_synced")
    return {"status": "synced", "pull_request_id": pr.id}
