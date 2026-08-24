from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.deps import get_current_user_id
from app.models.pull_request import PullRequest, PRState
from app.repositories.repo_repository import RepositoryRepository
from app.repositories.pr_repository import PullRequestRepository
from app.repositories.user_repository import UserRepository
from app.schemas.pull_request import PullRequestResponse, PullRequestDetailResponse
from app.services.github_service import GitHubService

router = APIRouter()


@router.post("/sync/{repo_id}", response_model=List[PullRequestResponse])
async def sync_repository_pull_requests(
    repo_id: str,
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Sync pull requests from GitHub for a connected repository."""
    repo_repo = RepositoryRepository(db)
    user_repo = UserRepository(db)
    pr_repo = PullRequestRepository(db)

    repo = await repo_repo.get_by_id(repo_id)
    if not repo or repo.owner_id != current_user_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Repository not found")

    user = await user_repo.get_by_id(current_user_id)
    if not user or not user.github_access_token:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="GitHub token missing")

    gh_service = GitHubService(access_token=user.github_access_token)
    owner, repo_name = repo.full_name.split("/")
    gh_prs = await gh_service.get_repository_pull_requests(owner, repo_name)

    synced_prs = []
    for gh_pr in gh_prs:
        existing_pr = await pr_repo.get_by_github_pr_id(gh_pr["id"])
        state = PRState.OPEN if gh_pr["state"] == "open" else (PRState.MERGED if gh_pr.get("merged_at") else PRState.CLOSED)
        
        if existing_pr:
            updated = await pr_repo.update(existing_pr, {
                "title": gh_pr["title"],
                "description": gh_pr.get("body"),
                "state": state,
                "head_sha": gh_pr["head"]["sha"],
                "base_sha": gh_pr["base"]["sha"],
            })
            synced_prs.append(updated)
        else:
            new_pr = PullRequest(
                repository_id=repo.id,
                github_pr_number=gh_pr["number"],
                github_pr_id=gh_pr["id"],
                title=gh_pr["title"],
                description=gh_pr.get("body"),
                author_github_username=gh_pr["user"]["login"],
                author_avatar_url=gh_pr["user"].get("avatar_url"),
                state=state,
                head_branch=gh_pr["head"]["ref"],
                base_branch=gh_pr["base"]["ref"],
                head_sha=gh_pr["head"]["sha"],
                base_sha=gh_pr["base"]["sha"],
                diff_url=gh_pr.get("diff_url"),
            )
            created = await pr_repo.create(new_pr)
            synced_prs.append(created)

    return synced_prs


@router.get("/repo/{repo_id}", response_model=List[PullRequestResponse])
async def list_repo_pull_requests(
    repo_id: str,
    state: Optional[PRState] = None,
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Fetch pull requests for a given repository."""
    pr_repo = PullRequestRepository(db)
    return await pr_repo.get_repo_pull_requests(repo_id, state=state)


@router.get("/{pr_id}", response_model=PullRequestDetailResponse)
async def get_pull_request_detail(
    pr_id: str,
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Fetch detailed pull request record including unified diff content."""
    pr_repo = PullRequestRepository(db)
    repo_repo = RepositoryRepository(db)
    user_repo = UserRepository(db)

    pr = await pr_repo.get_by_id(pr_id)
    if not pr:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pull request not found")

    repo = await repo_repo.get_by_id(pr.repository_id)
    user = await user_repo.get_by_id(current_user_id)

    diff_content = None
    if user and user.github_access_token and repo:
        owner, repo_name = repo.full_name.split("/")
        gh_service = GitHubService(access_token=user.github_access_token)
        try:
            diff_content = await gh_service.get_pull_request_diff(owner, repo_name, pr.github_pr_number)
        except Exception:
            diff_content = "Failed to fetch diff from GitHub API"

    response = PullRequestDetailResponse.model_validate(pr)
    response.diff_content = diff_content
    return response
