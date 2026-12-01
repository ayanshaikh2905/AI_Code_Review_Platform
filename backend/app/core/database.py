from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.pool import NullPool

from app.core.config import settings


def _engine_kwargs() -> dict:
    kwargs: dict = {"echo": settings.DEBUG and settings.ENVIRONMENT == "development", "pool_pre_ping": True}
    if not settings.SQLALCHEMY_DATABASE_URI.startswith("sqlite"):
        kwargs.update(pool_size=settings.DB_POOL_SIZE, max_overflow=settings.DB_MAX_OVERFLOW)
    return kwargs


# Engine used by the API process (one long-lived event loop).
engine: AsyncEngine = create_async_engine(settings.SQLALCHEMY_DATABASE_URI, **_engine_kwargs())

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


class Base(DeclarativeBase):
    """Declarative base for all ORM models."""


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency: one session per request, committed on success, rolled back on error."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


def create_worker_sessionmaker() -> tuple[AsyncEngine, async_sessionmaker[AsyncSession]]:
    """Build a pool-less engine for Celery tasks.

    Each task runs in its own short-lived event loop (asyncio.run); pooled asyncpg connections are
    bound to the loop that created them, so sharing the API engine across loops would break.
    """
    worker_engine = create_async_engine(settings.SQLALCHEMY_DATABASE_URI, poolclass=NullPool)
    return worker_engine, async_sessionmaker(bind=worker_engine, class_=AsyncSession, expire_on_commit=False)
