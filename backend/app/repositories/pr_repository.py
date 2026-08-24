from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from app.repositories.base import BaseRepository
from app.models.pull_request import PullRequest, Commit, PRState


class PullRequestRepository(BaseRepository[PullRequest]):
    def __init__(self, db: AsyncSession):
        super().__init__(PullRequest, db)

    async def get_by_github_pr_id(self, github_pr_id: int) -> Optional[PullRequest]:
        result = await self.db.execute(select(PullRequest).where(PullRequest.github_pr_id == github_pr_id))
        return result.scalars().first()

    async def get_by_repo_and_number(self, repository_id: str, pr_number: int) -> Optional[PullRequest]:
        result = await self.db.execute(
            select(PullRequest).where(
                PullRequest.repository_id == repository_id,
                PullRequest.github_pr_number == pr_number
            )
        )
        return result.scalars().first()

    async def get_repo_pull_requests(self, repository_id: str, state: Optional[PRState] = None) -> List[PullRequest]:
        query = select(PullRequest).where(PullRequest.repository_id == repository_id)
        if state:
            query = query.where(PullRequest.state == state)
        query = query.order_by(PullRequest.created_at.desc())
        result = await self.db.execute(query)
        return list(result.scalars().all())
