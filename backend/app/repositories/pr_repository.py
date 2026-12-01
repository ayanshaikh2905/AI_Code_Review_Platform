from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.models.pull_request import PRState, PullRequest
from app.models.repository import Repository
from app.repositories.base import BaseRepository


class PullRequestRepository(BaseRepository[PullRequest]):
    def __init__(self, db: AsyncSession):
        super().__init__(PullRequest, db)

    async def get_by_github_pr_id(self, github_pr_id: int) -> PullRequest | None:
        result = await self.db.execute(select(PullRequest).where(PullRequest.github_pr_id == github_pr_id))
        return result.scalars().first()

    async def get_owned(self, pr_id: str, owner_id: str) -> PullRequest | None:
        """Fetch a PR only if its repository belongs to the given user (prevents IDOR)."""
        result = await self.db.execute(
            select(PullRequest)
            .join(Repository, Repository.id == PullRequest.repository_id)
            .where(PullRequest.id == pr_id, Repository.owner_id == owner_id)
        )
        return result.scalars().first()

    async def get_repo_pull_requests(
        self, repository_id: str, state: PRState | None = None, limit: int = 100, offset: int = 0
    ) -> list[PullRequest]:
        query = select(PullRequest).where(PullRequest.repository_id == repository_id)
        if state:
            query = query.where(PullRequest.state == state)
        query = query.order_by(PullRequest.updated_at.desc()).limit(limit).offset(offset)
        result = await self.db.execute(query)
        return list(result.scalars().all())
