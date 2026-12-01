import os

# Configure the app for tests *before* any app module is imported.
os.environ.update(
    {
        "ENVIRONMENT": "test",
        "DATABASE_URL": "sqlite+aiosqlite:///:memory:",
        "RATE_LIMIT_ENABLED": "false",
        "SECRET_KEY": "test-secret-key-0123456789abcdef0123456789",
        "REFRESH_SECRET_KEY": "test-refresh-key-0123456789abcdef012345678",
        "GITHUB_WEBHOOK_SECRET": "",
        "GITHUB_CLIENT_ID": "test-client-id",
        "GITHUB_CLIENT_SECRET": "test-client-secret",
    }
)

from collections.abc import AsyncGenerator  # noqa: E402
from dataclasses import dataclass  # noqa: E402

import pytest  # noqa: E402
from httpx import ASGITransport, AsyncClient  # noqa: E402
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

import app.models  # noqa: E402,F401  - register models on Base.metadata
from app.core.database import Base, get_db  # noqa: E402
from app.core.security import create_access_token, get_password_hash  # noqa: E402
from app.main import app  # noqa: E402
from app.models.pull_request import PRState, PullRequest  # noqa: E402
from app.models.repository import Repository  # noqa: E402
from app.models.user import User, UserRole  # noqa: E402


@pytest.fixture
async def engine():
    # StaticPool keeps a single connection so the in-memory database is shared across sessions.
    eng = create_async_engine("sqlite+aiosqlite:///:memory:", poolclass=StaticPool)
    async with eng.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield eng
    await eng.dispose()


@pytest.fixture
def session_factory(engine):
    return async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)


@pytest.fixture
async def db_session(session_factory) -> AsyncGenerator[AsyncSession, None]:
    async with session_factory() as session:
        yield session


@pytest.fixture
async def client(session_factory) -> AsyncGenerator[AsyncClient, None]:
    async def _override_get_db():
        async with session_factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    app.dependency_overrides[get_db] = _override_get_db
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
def queued_reviews(monkeypatch) -> list[str]:
    """Capture Celery enqueues instead of talking to a broker."""
    calls: list[str] = []
    from app.workers.tasks import review_tasks

    monkeypatch.setattr(review_tasks.run_ai_code_review, "delay", lambda review_id: calls.append(review_id))
    return calls


@dataclass
class Seed:
    user: User
    repo: Repository
    pr: PullRequest
    headers: dict[str, str]


async def make_user(db: AsyncSession, email: str, github_token: str | None = "gho_testtoken") -> User:
    user = User(
        email=email,
        hashed_password=get_password_hash("correct-horse-battery"),
        full_name=email.split("@")[0],
        role=UserRole.DEVELOPER,
        is_active=True,
        github_access_token=github_token,
    )
    db.add(user)
    await db.flush()
    return user


async def seed_user_with_pr(db: AsyncSession, email: str, gh_id: int) -> Seed:
    user = await make_user(db, email)
    repo = Repository(
        github_repo_id=gh_id,
        name=f"repo{gh_id}",
        full_name=f"octo/repo{gh_id}",
        clone_url=f"https://github.com/octo/repo{gh_id}.git",
        owner_id=user.id,
    )
    db.add(repo)
    await db.flush()
    pr = PullRequest(
        repository_id=repo.id,
        github_pr_number=7,
        github_pr_id=3_000_000_000 + gh_id,  # beyond 32-bit, like real GitHub IDs
        title="Add login endpoint",
        author_github_username="octocat",
        state=PRState.OPEN,
        head_branch="feature",
        base_branch="main",
        head_sha="a" * 40,
        base_sha="b" * 40,
    )
    db.add(pr)
    await db.commit()
    token = create_access_token(subject=user.id)
    return Seed(user=user, repo=repo, pr=pr, headers={"Authorization": f"Bearer {token}"})


@pytest.fixture
async def alice(db_session) -> Seed:
    return await seed_user_with_pr(db_session, "alice@example.com", 101)


@pytest.fixture
async def bob(db_session) -> Seed:
    return await seed_user_with_pr(db_session, "bob@example.com", 202)
