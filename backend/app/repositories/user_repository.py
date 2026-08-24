from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from app.repositories.base import BaseRepository
from app.models.user import User
from app.models.session import UserSession


class UserRepository(BaseRepository[User]):
    def __init__(self, db: AsyncSession):
        super().__init__(User, db)

    async def get_by_email(self, email: str) -> Optional[User]:
        result = await self.db.execute(select(User).where(User.email == email.lower()))
        return result.scalars().first()

    async def get_by_github_id(self, github_id: int) -> Optional[User]:
        result = await self.db.execute(select(User).where(User.github_id == github_id))
        return result.scalars().first()

    async def create_session(self, session_obj: UserSession) -> UserSession:
        self.db.add(session_obj)
        await self.db.flush()
        return session_obj

    async def get_session_by_token_hash(self, token_hash: str) -> Optional[UserSession]:
        result = await self.db.execute(
            select(UserSession).where(
                UserSession.refresh_token_hash == token_hash,
                UserSession.is_revoked == False
            )
        )
        return result.scalars().first()

    async def revoke_session(self, session_obj: UserSession) -> None:
        session_obj.is_revoked = True
        await self.db.flush()
