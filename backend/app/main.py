from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy import text

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.database import engine
from app.core.exceptions import register_exception_handlers
from app.core.logging import logger, setup_logging
from app.core.middleware import RateLimitMiddleware, RequestContextMiddleware, SecurityHeadersMiddleware
from app.core.redis import close_redis, get_redis


@asynccontextmanager
async def lifespan(_: FastAPI):
    setup_logging()
    logger.info("app_startup", project=settings.PROJECT_NAME, version=settings.VERSION, env=settings.ENVIRONMENT)
    if settings.REVIEW_EXECUTION_MODE == "inline":
        from app.workers.inline import fail_interrupted_reviews

        try:
            interrupted = await fail_interrupted_reviews()
            if interrupted:
                logger.warning("interrupted_reviews_marked_failed", count=interrupted)
        except Exception as exc:  # noqa: BLE001 - never block startup on housekeeping
            logger.warning("interrupted_review_cleanup_failed", error=str(exc))
    yield
    await close_redis()
    await engine.dispose()
    logger.info("app_shutdown")


def create_app() -> FastAPI:
    docs_enabled = settings.ENABLE_API_DOCS
    app = FastAPI(
        title=settings.PROJECT_NAME,
        version=settings.VERSION,
        description="AI-assisted pull-request review: static security analysis plus LLM code review.",
        openapi_url=f"{settings.API_V1_STR}/openapi.json" if docs_enabled else None,
        docs_url="/docs" if docs_enabled else None,
        redoc_url="/redoc" if docs_enabled else None,
        lifespan=lifespan,
    )

    # Middleware executes in reverse order of registration: the last added runs first.
    app.add_middleware(
        RateLimitMiddleware, requests_per_minute=settings.RATE_LIMIT_PER_MINUTE, enabled=settings.RATE_LIMIT_ENABLED
    )
    app.add_middleware(SecurityHeadersMiddleware)
    if settings.BACKEND_CORS_ORIGINS:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.BACKEND_CORS_ORIGINS,
            allow_credentials=True,
            allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
            allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
            expose_headers=["X-Request-ID"],
        )
    app.add_middleware(RequestContextMiddleware)

    register_exception_handlers(app)
    app.include_router(api_router, prefix=settings.API_V1_STR)

    @app.get("/health", tags=["Health"])
    async def liveness():
        """Liveness probe: the process is up and serving requests."""
        return {"status": "ok", "version": settings.VERSION}

    @app.get("/health/ready", tags=["Health"])
    async def readiness():
        """Readiness probe: dependencies (database, Redis) are reachable."""
        checks: dict[str, str] = {}
        try:
            async with engine.connect() as conn:
                await conn.execute(text("SELECT 1"))
            checks["database"] = "ok"
        except Exception as exc:  # noqa: BLE001 - report, don't raise
            checks["database"] = f"error: {exc.__class__.__name__}"
        try:
            await (await get_redis()).ping()
            checks["redis"] = "ok"
        except Exception as exc:  # noqa: BLE001
            checks["redis"] = f"error: {exc.__class__.__name__}"

        healthy = all(v == "ok" for v in checks.values())
        return JSONResponse(
            status_code=status.HTTP_200_OK if healthy else status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"status": "ok" if healthy else "degraded", "checks": checks},
        )

    if settings.STATIC_DIR:
        mount_frontend(app, Path(settings.STATIC_DIR))

    return app


_SPA_CSP = (
    "default-src 'self'; img-src 'self' data: https://avatars.githubusercontent.com https://github.com; "
    "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src 'self' https://fonts.gstatic.com; "
    "script-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
)


def mount_frontend(app: FastAPI, static_root: Path) -> None:
    """Serve the built single-page app from the API process (single-service deployments)."""
    static_root = static_root.resolve()
    index_file = static_root / "index.html"
    if not index_file.is_file():
        logger.warning("static_dir_missing_index", path=str(static_root))
        return

    @app.api_route("/{full_path:path}", methods=["GET", "HEAD"], include_in_schema=False)
    async def spa(full_path: str):
        if full_path.startswith("api/"):
            return JSONResponse(status_code=status.HTTP_404_NOT_FOUND, content={"detail": "Not Found"})
        candidate = (static_root / full_path).resolve()
        # Serve real files (hashed assets, favicon); guard against path traversal.
        if full_path and candidate.is_file() and candidate.is_relative_to(static_root):
            cache = "public, max-age=31536000, immutable" if full_path.startswith("assets/") else "public, max-age=3600"
            return FileResponse(candidate, headers={"Cache-Control": cache})
        # Everything else is a client-side route: return the app shell, never cached.
        return FileResponse(index_file, headers={"Cache-Control": "no-cache", "Content-Security-Policy": _SPA_CSP})


app = create_app()
