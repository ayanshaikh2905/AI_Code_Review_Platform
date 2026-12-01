from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.models.repository import Repository
from app.repositories.base import BaseRepository


class RepositoryRepository(BaseRepository[Repository]):
    def __init__(self, db: AsyncSession):
        super().__init__(Repository, db)

    async def get_by_github_id(self, github_repo_id: int) -> Repository | None:
        result = await self.db.execute(select(Repository).where(Repository.github_repo_id == github_repo_id))
        return result.scalars().first()

    async def get_by_full_name(self, full_name: str) -> Repository | None:
        result = await self.db.execute(select(Repository).where(Repository.full_name == full_name))
        return result.scalars().first()

    async def get_owned(self, repo_id: str, owner_id: str) -> Repository | None:
        result = await self.db.execute(
            select(Repository).where(Repository.id == repo_id, Repository.owner_id == owner_id)
        )
        return result.scalars().first()

    async def get_user_repositories(self, owner_id: str) -> list[Repository]:
        result = await self.db.execute(
            select(Repository).where(Repository.owner_id == owner_id).order_by(Repository.full_name)
        )
        return list(result.scalars().all())
