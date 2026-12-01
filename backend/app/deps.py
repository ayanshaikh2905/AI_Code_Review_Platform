from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.core.security import decode_access_token
from app.models.user import User
from app.repositories.user_repository import UserRepository

oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.API_V1_STR}/auth/token")

_CREDENTIALS_ERROR = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Invalid or expired access token",
    headers={"WWW-Authenticate": "Bearer"},
)

DbSession = Annotated[AsyncSession, Depends(get_db)]


async def get_current_user(token: Annotated[str, Depends(oauth2_scheme)], db: DbSession) -> User:
    """Resolve the bearer token to an active user. Deactivated users are rejected immediately,
    even if they still hold an unexpired token."""
    payload = decode_access_token(token)
    if not payload:
        raise _CREDENTIALS_ERROR
    user = await UserRepository(db).get_by_id(payload["sub"])
    if not user or not user.is_active:
        raise _CREDENTIALS_ERROR
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def client_meta(request: Request) -> tuple[str | None, str | None]:
    """(client IP, user agent) for session auditing."""
    return (request.client.host if request.client else None, request.headers.get("user-agent"))
