from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.config import settings
from app.schemas.auth import Token, UserLogin, RefreshTokenRequest, GitHubOAuthCode
from app.schemas.user import UserCreate, UserResponse
from app.services.auth_service import AuthService

router = APIRouter()


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(user_in: UserCreate, db: AsyncSession = Depends(get_db)):
    """Register a new developer user with email and password."""
    auth_service = AuthService(db)
    user = await auth_service.register_user(user_in)
    return user


@router.post("/login", response_model=Token)
async def login(credentials: UserLogin, request: Request, db: AsyncSession = Depends(get_db)):
    """Authenticate user with email and password, returning JWT access and refresh tokens."""
    auth_service = AuthService(db)
    user = await auth_service.authenticate_user(credentials)
    client_ip = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")
    return await auth_service.create_user_tokens(user, ip_address=client_ip, user_agent=user_agent)


@router.post("/refresh", response_model=Token)
async def refresh_token(body: RefreshTokenRequest, db: AsyncSession = Depends(get_db)):
    """Refresh access token using a valid refresh token."""
    auth_service = AuthService(db)
    return await auth_service.refresh_access_token(body.refresh_token)


@router.get("/github/url")
async def get_github_oauth_url():
    """Get GitHub OAuth authorization URL for client redirect."""
    url = f"https://github.com/login/oauth/authorize?client_id={settings.GITHUB_CLIENT_ID}&scope=user:email%20repo"
    return {"url": url}


@router.post("/github/callback", response_model=Token)
async def github_oauth_callback(payload: GitHubOAuthCode, request: Request, db: AsyncSession = Depends(get_db)):
    """Exchange GitHub authorization code for user session tokens."""
    auth_service = AuthService(db)
    user = await auth_service.authenticate_github_code(payload.code)
    client_ip = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")
    return await auth_service.create_user_tokens(user, ip_address=client_ip, user_agent=user_agent)
