from typing import Annotated

from fastapi import APIRouter, Query

from app.core.exceptions import AppError, GitHubAPIError, NotFoundError
from app.deps import CurrentUser, DbSession
from app.models.pull_request import PRState
from app.repositories.pr_repository import PullRequestRepository
from app.repositories.repo_repository import RepositoryRepository
from app.schemas.pull_request import PullRequestDetailResponse, PullRequestResponse
from app.services.github_service import GitHubService
from app.services.pull_request_service import upsert_pull_request

router = APIRouter()


@router.post("/sync/{repo_id}", response_model=list[PullRequestResponse])
async def sync_repository_pull_requests(repo_id: str, user: CurrentUser, db: DbSession):
    """Pull the latest pull requests for a connected repository from GitHub."""
    repo = await RepositoryRepository(db).get_owned(repo_id, user.id)
    if not repo:
        raise NotFoundError("Repository not found")
    if not user.github_access_token:
        raise AppError("Connect your GitHub account to sync pull requests")

    owner, name = repo.full_name.split("/", 1)
    gh_prs = await GitHubService(access_token=user.github_access_token).get_repository_pull_requests(owner, name)

    pr_repo = PullRequestRepository(db)
    return [await upsert_pull_request(pr_repo, repo, gh_pr) for gh_pr in gh_prs]


@router.get("/repo/{repo_id}", response_model=list[PullRequestResponse])
async def list_repo_pull_requests(
    repo_id: str,
    user: CurrentUser,
    db: DbSession,
    state: PRState | None = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 100,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    """Pull requests stored for a repository the user owns."""
    if not await RepositoryRepository(db).get_owned(repo_id, user.id):
        raise NotFoundError("Repository not found")
    return await PullRequestRepository(db).get_repo_pull_requests(repo_id, state=state, limit=limit, offset=offset)


@router.get("/{pr_id}", response_model=PullRequestDetailResponse)
async def get_pull_request_detail(pr_id: str, user: CurrentUser, db: DbSession):
    """Pull request details including the unified diff (fetched live from GitHub)."""
    pr = await PullRequestRepository(db).get_owned(pr_id, user.id)
    if not pr:
        raise NotFoundError("Pull request not found")

    response = PullRequestDetailResponse.model_validate(pr)
    repo = await RepositoryRepository(db).get_by_id(pr.repository_id)
    if repo and user.github_access_token:
        owner, name = repo.full_name.split("/", 1)
        try:
            response.diff_content = await GitHubService(access_token=user.github_access_token).get_pull_request_diff(
                owner, name, pr.github_pr_number
            )
        except GitHubAPIError as exc:
            response.diff_error = exc.detail
    else:
        response.diff_error = "Connect your GitHub account to view the diff"
    response.repository_full_name = repo.full_name if repo else None
    return response
