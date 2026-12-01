from typing import Any

from fastapi import APIRouter, Response, status

from app.core.exceptions import AppError, ConflictError, NotFoundError
from app.deps import CurrentUser, DbSession
from app.models.repository import Repository, RepoStatus
from app.models.user import User
from app.repositories.repo_repository import RepositoryRepository
from app.schemas.repo import GitHubRepositorySummary, RepositoryImport, RepositoryResponse, RepositoryUpdate
from app.services.github_service import GitHubService

router = APIRouter()


def _require_github(user: User) -> GitHubService:
    if not user.github_access_token:
        raise AppError("Connect your GitHub account to access repositories")
    return GitHubService(access_token=user.github_access_token)


def _summarize(gh_repo: dict[str, Any], connected_ids: set[int]) -> GitHubRepositorySummary:
    return GitHubRepositorySummary(
        github_repo_id=gh_repo["id"],
        name=gh_repo["name"],
        full_name=gh_repo["full_name"],
        clone_url=gh_repo["clone_url"],
        default_branch=gh_repo.get("default_branch") or "main",
        is_private=bool(gh_repo.get("private")),
        language=gh_repo.get("language"),
        description=gh_repo.get("description"),
        is_connected=gh_repo["id"] in connected_ids,
    )


@router.get("/github-available", response_model=list[GitHubRepositorySummary])
async def list_available_github_repos(user: CurrentUser, db: DbSession):
    """Repositories the user can access on GitHub, flagged if already connected."""
    gh_repos = await _require_github(user).get_user_repositories()
    connected = {r.github_repo_id for r in await RepositoryRepository(db).get_user_repositories(user.id)}
    return [_summarize(r, connected) for r in gh_repos]


@router.post("/import", response_model=RepositoryResponse, status_code=status.HTTP_201_CREATED)
async def import_repository(payload: RepositoryImport, user: CurrentUser, db: DbSession):
    """Connect a GitHub repository for automated review."""
    repo_repo = RepositoryRepository(db)
    if await repo_repo.get_by_github_id(payload.github_repo_id):
        raise ConflictError("This repository is already connected")

    return await repo_repo.create(Repository(**payload.model_dump(), status=RepoStatus.ACTIVE, owner_id=user.id))


@router.get("", response_model=list[RepositoryResponse])
async def get_user_repositories(user: CurrentUser, db: DbSession):
    """Repositories connected by the current user."""
    return await RepositoryRepository(db).get_user_repositories(user.id)


@router.get("/{repo_id}", response_model=RepositoryResponse)
async def get_repository_detail(repo_id: str, user: CurrentUser, db: DbSession):
    repo = await RepositoryRepository(db).get_owned(repo_id, user.id)
    if not repo:
        raise NotFoundError("Repository not found")
    return repo


@router.patch("/{repo_id}", response_model=RepositoryResponse)
async def update_repository_settings(repo_id: str, payload: RepositoryUpdate, user: CurrentUser, db: DbSession):
    """Update review settings (auto-review, inline comments, status)."""
    repo_repo = RepositoryRepository(db)
    repo = await repo_repo.get_owned(repo_id, user.id)
    if not repo:
        raise NotFoundError("Repository not found")
    return await repo_repo.update(repo, payload.model_dump(exclude_unset=True))


@router.delete("/{repo_id}", status_code=status.HTTP_204_NO_CONTENT)
async def disconnect_repository(repo_id: str, user: CurrentUser, db: DbSession) -> Response:
    """Disconnect a repository. Its pull requests and reviews are deleted."""
    repo_repo = RepositoryRepository(db)
    repo = await repo_repo.get_owned(repo_id, user.id)
    if not repo:
        raise NotFoundError("Repository not found")
    await db.delete(repo)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
