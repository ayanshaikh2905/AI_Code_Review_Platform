from fastapi import APIRouter

from app.api.v1.endpoints import analytics, auth, generator, pull_requests, repos, reviews, users, webhooks

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(users.router, prefix="/users", tags=["Users"])
api_router.include_router(repos.router, prefix="/repos", tags=["Repositories"])
api_router.include_router(pull_requests.router, prefix="/pull-requests", tags=["Pull Requests"])
api_router.include_router(webhooks.router, prefix="/webhooks", tags=["Webhooks"])
api_router.include_router(reviews.router, prefix="/reviews", tags=["AI Reviews"])
api_router.include_router(generator.router, prefix="/generator", tags=["AI Generators"])
api_router.include_router(analytics.router, prefix="/analytics", tags=["Analytics & Metrics"])
