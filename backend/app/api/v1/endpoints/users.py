from fastapi import APIRouter

from app.deps import CurrentUser, DbSession
from app.repositories.user_repository import UserRepository
from app.schemas.user import UserResponse, UserUpdate

router = APIRouter()


@router.get("/me", response_model=UserResponse)
async def get_current_user_profile(user: CurrentUser):
    """Profile of the authenticated user."""
    return user


@router.patch("/me", response_model=UserResponse)
async def update_current_user_profile(payload: UserUpdate, user: CurrentUser, db: DbSession):
    """Update editable profile fields."""
    return await UserRepository(db).update(user, payload.model_dump(exclude_unset=True))


@router.delete("/me/github", response_model=UserResponse)
async def disconnect_github(user: CurrentUser, db: DbSession):
    """Forget the stored GitHub access token."""
    return await UserRepository(db).update(user, {"github_access_token": None})
