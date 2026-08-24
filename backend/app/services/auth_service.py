import hashlib
from datetime import datetime, timedelta, timezone
from typing import Dict, Any, Tuple, Optional
import httpx
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import get_password_hash, verify_password, create_access_token, create_refresh_token, decode_refresh_token
from app.models.user import User, UserRole
from app.models.session import UserSession
from app.repositories.user_repository import UserRepository
from app.schemas.user import UserCreate
from app.schemas.auth import Token, UserLogin


class AuthService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.user_repo = UserRepository(db)

    def _hash_token(self, token: str) -> str:
        return hashlib.sha256(token.encode()).hexdigest()

    async def register_user(self, user_in: UserCreate) -> User:
        existing_user = await self.user_repo.get_by_email(user_in.email)
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User with this email address already exists",
            )

        hashed_password = get_password_hash(user_in.password)
        new_user = User(
            email=user_in.email.lower(),
            hashed_password=hashed_password,
            full_name=user_in.full_name,
            role=UserRole.DEVELOPER,
            is_active=True,
        )
        return await self.user_repo.create(new_user)

    async def authenticate_user(self, credentials: UserLogin) -> User:
        user = await self.user_repo.get_by_email(credentials.email)
        if not user or not user.hashed_password:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect email or password",
            )

        if not verify_password(credentials.password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect email or password",
            )

        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User account is deactivated",
            )

        return user

    async def create_user_tokens(self, user: User, ip_address: Optional[str] = None, user_agent: Optional[str] = None) -> Token:
        access_token = create_access_token(subject=user.id, extra_claims={"role": user.role.value})
        refresh_token = create_refresh_token(subject=user.id)
        
        token_hash = self._hash_token(refresh_token)
        expires_at = datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)

        user_session = UserSession(
            user_id=user.id,
            refresh_token_hash=token_hash,
            ip_address=ip_address,
            user_agent=user_agent,
            expires_at=expires_at,
        )
        await self.user_repo.create_session(user_session)

        return Token(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        )

    async def refresh_access_token(self, refresh_token: str) -> Token:
        payload = decode_refresh_token(refresh_token)
        if not payload:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired refresh token",
            )

        user_id = payload.get("sub")
        token_hash = self._hash_token(refresh_token)
        
        session_obj = await self.user_repo.get_session_by_token_hash(token_hash)
        if not session_obj or session_obj.user_id != user_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Refresh token has been revoked or is invalid",
            )

        user = await self.user_repo.get_by_id(user_id)
        if not user or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User account is inactive or not found",
            )

        # Rotate refresh token
        await self.user_repo.revoke_session(session_obj)
        return await self.create_user_tokens(user)

    async def authenticate_github_code(self, code: str) -> User:
        """Exchange GitHub OAuth code for access token and upsert user."""
        async with httpx.AsyncClient() as client:
            token_res = await client.post(
                "https://github.com/login/oauth/access_token",
                headers={"Accept": "application/json"},
                data={
                    "client_id": settings.GITHUB_CLIENT_ID,
                    "client_secret": settings.GITHUB_CLIENT_SECRET,
                    "code": code,
                },
            )
            token_data = token_res.json()
            gh_access_token = token_data.get("access_token")
            if not gh_access_token:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Failed to authenticate with GitHub",
                )

            # Fetch GitHub user profile
            user_res = await client.get(
                f"{settings.GITHUB_API_URL}/user",
                headers={"Authorization": f"Bearer {gh_access_token}"},
            )
            gh_user = user_res.json()
            
            # Fetch user email if missing
            email = gh_user.get("email")
            if not email:
                emails_res = await client.get(
                    f"{settings.GITHUB_API_URL}/user/emails",
                    headers={"Authorization": f"Bearer {gh_access_token}"},
                )
                emails = emails_res.json()
                if isinstance(emails, list) and len(emails) > 0:
                    primary_email = next((e["email"] for e in emails if e.get("primary")), emails[0]["email"])
                    email = primary_email

        if not email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Could not retrieve email from GitHub profile",
            )

        # Upsert User
        user = await self.user_repo.get_by_github_id(gh_user["id"])
        if not user:
            user = await self.user_repo.get_by_email(email)

        if user:
            # Update GitHub metadata
            await self.user_repo.update(user, {
                "github_id": gh_user["id"],
                "github_username": gh_user["login"],
                "github_access_token": gh_access_token,
                "avatar_url": gh_user.get("avatar_url"),
                "full_name": user.full_name or gh_user.get("name"),
            })
        else:
            user = User(
                email=email.lower(),
                github_id=gh_user["id"],
                github_username=gh_user["login"],
                github_access_token=gh_access_token,
                avatar_url=gh_user.get("avatar_url"),
                full_name=gh_user.get("name") or gh_user["login"],
                role=UserRole.DEVELOPER,
                is_active=True,
            )
            user = await self.user_repo.create(user)

        return user
