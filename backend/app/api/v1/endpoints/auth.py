from typing import Annotated
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, Query, Request, Response, status
from fastapi.security import OAuth2PasswordRequestForm

from app.core.config import settings
from app.core.exceptions import ServiceUnavailableError
from app.deps import DbSession, client_meta
from app.schemas.auth import GitHubOAuthCode, GitHubOAuthURL, RefreshTokenRequest, Token, UserLogin
from app.schemas.user import UserCreate, UserResponse
from app.services.auth_service import AuthService

router = APIRouter()


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(user_in: UserCreate, db: DbSession):
    """Create a developer account with email and password."""
    return await AuthService(db).register_user(user_in)


@router.post("/login", response_model=Token)
async def login(credentials: UserLogin, request: Request, db: DbSession):
    """Authenticate with email and password; returns an access/refresh token pair."""
    service = AuthService(db)
    user = await service.authenticate_user(credentials)
    ip, ua = client_meta(request)
    return await service.create_user_tokens(user, ip_address=ip, user_agent=ua)


@router.post("/token", response_model=Token, include_in_schema=False)
async def login_oauth2_form(form: Annotated[OAuth2PasswordRequestForm, Depends()], request: Request, db: DbSession):
    """OAuth2 password-flow endpoint so the Swagger UI "Authorize" button works."""
    return await login(UserLogin(email=form.username, password=form.password), request, db)


@router.post("/refresh", response_model=Token)
async def refresh_token(body: RefreshTokenRequest, request: Request, db: DbSession):
    """Rotate the refresh token and issue a new token pair."""
    ip, ua = client_meta(request)
    return await AuthService(db).refresh_access_token(body.refresh_token, ip_address=ip, user_agent=ua)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(body: RefreshTokenRequest, db: DbSession) -> Response:
    """Revoke the given refresh token. Idempotent."""
    await AuthService(db).logout(body.refresh_token)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/github/url", response_model=GitHubOAuthURL)
async def get_github_oauth_url(state: Annotated[str, Query(min_length=16, max_length=128)]):
    """Build the GitHub authorization URL. The client supplies a random `state` and must verify
    that GitHub echoes it back on the callback (CSRF protection)."""
    if not settings.github_oauth_enabled:
        raise ServiceUnavailableError("GitHub sign-in is not configured on this server")
    params = {"client_id": settings.GITHUB_CLIENT_ID, "scope": "read:user user:email repo", "state": state}
    if settings.GITHUB_OAUTH_REDIRECT_URI:
        params["redirect_uri"] = settings.GITHUB_OAUTH_REDIRECT_URI
    return GitHubOAuthURL(url=f"{settings.GITHUB_OAUTH_URL}/authorize?{urlencode(params)}")


@router.post("/github/callback", response_model=Token)
async def github_oauth_callback(payload: GitHubOAuthCode, request: Request, db: DbSession):
    """Exchange a GitHub authorization code for platform session tokens."""
    if not settings.github_oauth_enabled:
        raise ServiceUnavailableError("GitHub sign-in is not configured on this server")
    service = AuthService(db)
    user = await service.authenticate_github_code(payload.code)
    ip, ua = client_meta(request)
    return await service.create_user_tokens(user, ip_address=ip, user_agent=ua)
