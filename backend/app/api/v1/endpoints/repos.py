from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.deps import get_current_user_id
from app.models.repository import Repository, RepoStatus
from app.repositories.repo_repository import RepositoryRepository
from app.repositories.user_repository import UserRepository
from app.schemas.repo import RepositoryResponse, RepositoryImport, RepositoryUpdate
from app.services.github_service import GitHubService

router = APIRouter()


@router.get("/github-available", response_model=List[dict])
async def list_available_github_repos(
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Fetch all repositories accessible via authenticated user's GitHub account."""
    user_repo = UserRepository(db)
    user = await user_repo.get_by_id(current_user_id)
    if not user or not user.github_access_token:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="GitHub account not connected or access token expired",
        )

    gh_service = GitHubService(access_token=user.github_access_token)
    return await gh_service.get_user_repositories()


@router.post("/import", response_model=RepositoryResponse, status_code=status.HTTP_201_CREATED)
async def import_repository(
    payload: RepositoryImport,
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Connect/Import a GitHub repository for automated AI code review."""
    repo_repo = RepositoryRepository(db)
    existing = await repo_repo.get_by_github_id(payload.github_repo_id)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Repository is already connected to the platform",
        )

    new_repo = Repository(
        github_repo_id=payload.github_repo_id,
        name=payload.name,
        full_name=payload.full_name,
        clone_url=payload.clone_url,
        default_branch=payload.default_branch,
        is_private=payload.is_private,
        language=payload.language,
        description=payload.description,
        status=RepoStatus.ACTIVE,
        owner_id=current_user_id,
    )
    return await repo_repo.create(new_repo)


@router.get("", response_model=List[RepositoryResponse])
async def get_user_repositories(
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """List all connected repositories for current user."""
    repo_repo = RepositoryRepository(db)
    return await repo_repo.get_user_repositories(current_user_id)


@router.get("/{repo_id}", response_model=RepositoryResponse)
async def get_repository_detail(
    repo_id: str,
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Get details for a specific connected repository."""
    repo_repo = RepositoryRepository(db)
    repo = await repo_repo.get_by_id(repo_id)
    if not repo or repo.owner_id != current_user_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Repository not found")
    return repo


@router.put("/{repo_id}", response_model=RepositoryResponse)
async def update_repository_settings(
    repo_id: str,
    payload: RepositoryUpdate,
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Update settings (auto-review toggle, inline comments) for connected repository."""
    repo_repo = RepositoryRepository(db)
    repo = await repo_repo.get_by_id(repo_id)
    if not repo or repo.owner_id != current_user_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Repository not found")
    
    update_data = payload.model_dump(exclude_unset=True)
    return await repo_repo.update(repo, update_data)
