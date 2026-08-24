from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from app.repositories.base import BaseRepository
from app.models.repository import Repository, RepoStatus


class RepositoryRepository(BaseRepository[Repository]):
    def __init__(self, db: AsyncSession):
        super().__init__(Repository, db)

    async def get_by_github_id(self, github_repo_id: int) -> Optional[Repository]:
        result = await self.db.execute(select(Repository).where(Repository.github_repo_id == github_repo_id))
        return result.scalars().first()

    async def get_by_full_name(self, full_name: str) -> Optional[Repository]:
        result = await self.db.execute(select(Repository).where(Repository.full_name == full_name))
        return result.scalars().first()

    async def get_user_repositories(self, owner_id: str) -> List[Repository]:
        result = await self.db.execute(select(Repository).where(Repository.owner_id == owner_id))
        return list(result.scalars().all())
