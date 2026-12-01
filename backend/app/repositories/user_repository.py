from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.models.session import UserSession
from app.models.user import User
from app.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    def __init__(self, db: AsyncSession):
        super().__init__(User, db)

    async def get_by_email(self, email: str) -> User | None:
        result = await self.db.execute(select(User).where(User.email == email.lower()))
        return result.scalars().first()

    async def get_by_github_id(self, github_id: int) -> User | None:
        result = await self.db.execute(select(User).where(User.github_id == github_id))
        return result.scalars().first()

    async def create_session(self, session_obj: UserSession) -> UserSession:
        self.db.add(session_obj)
        await self.db.flush()
        return session_obj

    async def get_session_by_token_hash(self, token_hash: str, *, include_revoked: bool = False) -> UserSession | None:
        query = select(UserSession).where(UserSession.refresh_token_hash == token_hash)
        if not include_revoked:
            query = query.where(UserSession.is_revoked.is_(False))
        result = await self.db.execute(query)
        return result.scalars().first()

    async def revoke_session(self, session_obj: UserSession) -> None:
        session_obj.is_revoked = True
        await self.db.flush()

    async def revoke_all_sessions(self, user_id: str) -> int:
        result = await self.db.execute(
            update(UserSession)
            .where(UserSession.user_id == user_id, UserSession.is_revoked.is_(False))
            .values(is_revoked=True)
        )
        return result.rowcount or 0
