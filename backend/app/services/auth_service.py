from datetime import UTC, datetime, timedelta

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import AuthenticationError, ConflictError, GitHubAPIError, PermissionDeniedError
from app.core.logging import logger
from app.core.security import (
    DUMMY_PASSWORD_HASH,
    create_access_token,
    create_refresh_token,
    decode_refresh_token,
    get_password_hash,
    hash_token,
    verify_password,
)
from app.models.session import UserSession
from app.models.user import User, UserRole
from app.repositories.user_repository import UserRepository
from app.schemas.auth import Token, UserLogin
from app.schemas.user import UserCreate
from app.services.github_service import exchange_oauth_code


class AuthService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.user_repo = UserRepository(db)

    # --- Email / password ---------------------------------------------------
    async def register_user(self, user_in: UserCreate) -> User:
        if await self.user_repo.get_by_email(user_in.email):
            raise ConflictError("An account with this email address already exists")

        return await self.user_repo.create(
            User(
                email=user_in.email.lower(),
                hashed_password=get_password_hash(user_in.password),
                full_name=user_in.full_name,
                role=UserRole.DEVELOPER,
                is_active=True,
            )
        )

    async def authenticate_user(self, credentials: UserLogin) -> User:
        user = await self.user_repo.get_by_email(credentials.email)
        # Always run bcrypt so response time doesn't reveal whether the email exists.
        stored_hash = user.hashed_password if user and user.hashed_password else DUMMY_PASSWORD_HASH
        password_ok = verify_password(credentials.password, stored_hash)

        if not user or not user.hashed_password or not password_ok:
            raise AuthenticationError("Incorrect email or password")
        if not user.is_active:
            raise PermissionDeniedError("This account has been deactivated")
        return user

    # --- Tokens & sessions --------------------------------------------------
    async def create_user_tokens(
        self, user: User, ip_address: str | None = None, user_agent: str | None = None
    ) -> Token:
        access_token = create_access_token(subject=user.id, extra_claims={"role": user.role.value})
        refresh_token = create_refresh_token(subject=user.id)

        await self.user_repo.create_session(
            UserSession(
                user_id=user.id,
                refresh_token_hash=hash_token(refresh_token),
                ip_address=ip_address,
                user_agent=(user_agent or "")[:512] or None,
                expires_at=datetime.now(UTC) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
            )
        )
        return Token(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        )

    async def refresh_access_token(
        self, refresh_token: str, ip_address: str | None = None, user_agent: str | None = None
    ) -> Token:
        """Rotate a refresh token. Re-use of an already-rotated token revokes all of the user's sessions."""
        payload = decode_refresh_token(refresh_token)
        if not payload:
            raise AuthenticationError("Invalid or expired refresh token")

        user_id = payload["sub"]
        token_hash = hash_token(refresh_token)
        session_obj = await self.user_repo.get_session_by_token_hash(token_hash, include_revoked=True)

        if not session_obj or session_obj.user_id != user_id:
            raise AuthenticationError("Refresh token is not recognised")

        if session_obj.is_revoked:
            # A revoked token being presented again indicates theft: kill every session for this user.
            revoked = await self.user_repo.revoke_all_sessions(user_id)
            # Commit now: raising below makes the request dependency roll back the transaction.
            await self.db.commit()
            logger.warning("refresh_token_reuse_detected", user_id=user_id, sessions_revoked=revoked)
            raise AuthenticationError("Refresh token has been revoked")

        user = await self.user_repo.get_by_id(user_id)
        if not user or not user.is_active:
            raise AuthenticationError("User account is inactive or not found")

        await self.user_repo.revoke_session(session_obj)
        return await self.create_user_tokens(user, ip_address=ip_address, user_agent=user_agent)

    async def logout(self, refresh_token: str) -> None:
        session_obj = await self.user_repo.get_session_by_token_hash(hash_token(refresh_token))
        if session_obj:
            await self.user_repo.revoke_session(session_obj)

    # --- GitHub OAuth -------------------------------------------------------
    async def authenticate_github_code(self, code: str) -> User:
        """Exchange a GitHub OAuth code for an access token, then upsert the matching user."""
        gh_access_token = await exchange_oauth_code(code)
        gh_user, email = await self._fetch_github_identity(gh_access_token)

        user = await self.user_repo.get_by_github_id(gh_user["id"]) or await self.user_repo.get_by_email(email)
        github_fields = {
            "github_id": gh_user["id"],
            "github_username": gh_user["login"],
            "github_access_token": gh_access_token,
            "avatar_url": gh_user.get("avatar_url"),
        }

        if user:
            if not user.is_active:
                raise PermissionDeniedError("This account has been deactivated")
            github_fields["full_name"] = user.full_name or gh_user.get("name")
            return await self.user_repo.update(user, github_fields)

        return await self.user_repo.create(
            User(
                email=email.lower(),
                full_name=gh_user.get("name") or gh_user["login"],
                role=UserRole.DEVELOPER,
                is_active=True,
                **github_fields,
            )
        )

    @staticmethod
    async def _fetch_github_identity(gh_access_token: str) -> tuple[dict, str]:
        headers = {"Authorization": f"Bearer {gh_access_token}", "Accept": "application/vnd.github+json"}
        try:
            async with httpx.AsyncClient(base_url=settings.GITHUB_API_URL, headers=headers, timeout=15.0) as client:
                user_res = await client.get("/user")
                user_res.raise_for_status()
                gh_user = user_res.json()

                email = gh_user.get("email")
                if not email:
                    emails_res = await client.get("/user/emails")
                    emails_res.raise_for_status()
                    verified = [e for e in emails_res.json() if e.get("verified")]
                    primary = next((e for e in verified if e.get("primary")), verified[0] if verified else None)
                    email = primary["email"] if primary else None
        except httpx.HTTPError as exc:
            raise GitHubAPIError("Could not load your GitHub profile") from exc

        if not email:
            raise GitHubAPIError("Your GitHub account has no verified email address", upstream_status=400)
        return gh_user, email
