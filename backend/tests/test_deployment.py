"""Single-service deployment features: DATABASE_URL normalisation, Gemini provider, inline reviews, SPA serving."""

import httpx
import pytest
from httpx import ASGITransport, AsyncClient

from app.ai_engine.providers import GeminiProvider
from app.core.config import Settings, settings
from app.models.review import Review, ReviewStatus


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("postgres://u:p@h:5432/db", "postgresql+asyncpg://u:p@h:5432/db"),
        ("postgresql://u:p@h/db?sslmode=require", "postgresql+asyncpg://u:p@h/db?ssl=require"),
        ("postgresql+asyncpg://u:p@h/db", "postgresql+asyncpg://u:p@h/db"),
    ],
)
def test_database_url_is_normalised_for_asyncpg(raw, expected):
    assert Settings(_env_file=None, DATABASE_URL=raw).SQLALCHEMY_DATABASE_URI == expected


def test_gemini_provider_selection_and_no_openai_key_fallback(monkeypatch):
    s = Settings(_env_file=None, DEFAULT_LLM_PROVIDER="gemini", GEMINI_API_KEY="g-key", OPENAI_API_KEY="o-key")
    assert (s.active_llm_provider, s.active_llm_model) == ("gemini", "gemini-3.5-flash-lite")
    assert Settings(_env_file=None, DEFAULT_LLM_PROVIDER="gemini").active_llm_provider == "ollama"

    monkeypatch.setattr(settings, "GEMINI_API_KEY", None)
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "o-key")
    assert GeminiProvider().api_key is None  # must never borrow the OpenAI key


async def test_gemini_request_shape(monkeypatch):
    seen = {}

    async def handler(request: httpx.Request) -> httpx.Response:
        seen["url"] = str(request.url)
        seen["auth"] = request.headers["authorization"]
        seen["body"] = request.read().decode()
        return httpx.Response(200, json={"choices": [{"message": {"content": '{"ok": true}'}}]})

    real_client = httpx.AsyncClient
    monkeypatch.setattr(
        "app.ai_engine.providers.openai_provider.httpx.AsyncClient",
        lambda **kw: real_client(transport=httpx.MockTransport(handler), **kw),
    )
    out = await GeminiProvider(api_key="g-key").generate_completion("hi", json_mode=True)
    assert out == '{"ok": true}'
    assert seen["url"] == "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
    assert seen["auth"] == "Bearer g-key"
    assert "response_format" not in seen["body"]


async def test_inline_mode_schedules_review_in_process(client, alice, monkeypatch, queued_reviews):
    from app.api.v1.endpoints import reviews

    scheduled = []
    monkeypatch.setattr(settings, "REVIEW_EXECUTION_MODE", "inline")
    monkeypatch.setattr(reviews, "schedule_inline_review", scheduled.append)

    res = await client.post("/api/v1/reviews/trigger", json={"pull_request_id": alice.pr.id}, headers=alice.headers)
    assert res.status_code == 202
    assert scheduled == [res.json()["review_id"]]
    assert queued_reviews == []  # Celery not used


async def test_interrupted_reviews_are_failed_on_startup(db_session, alice, session_factory, monkeypatch):
    from app.workers import inline

    db_session.add(Review(pull_request_id=alice.pr.id, commit_sha="a" * 40, status=ReviewStatus.IN_PROGRESS))
    await db_session.commit()
    monkeypatch.setattr(inline, "AsyncSessionLocal", session_factory)

    assert await inline.fail_interrupted_reviews() == 1
    async with session_factory() as s:
        review = (await s.execute(Review.__table__.select())).first()
    assert review.status == ReviewStatus.FAILED


async def test_spa_is_served_alongside_api(tmp_path):
    from app.main import create_app, mount_frontend

    (tmp_path / "assets").mkdir()
    (tmp_path / "index.html").write_text("<html>app shell</html>")
    (tmp_path / "assets" / "app-123.js").write_text("console.log(1)")
    (tmp_path.parent / "secret.txt").write_text("nope")

    app = create_app()
    mount_frontend(app, tmp_path)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        assert (await c.get("/health")).json()["status"] == "ok"
        assert (await c.head("/review/some-id")).status_code == 200
        shell = await c.get("/review/some-id")
        assert shell.status_code == 200 and "app shell" in shell.text
        assert shell.headers["cache-control"] == "no-cache"
        asset = await c.get("/assets/app-123.js")
        assert "immutable" in asset.headers["cache-control"]
        assert (await c.get("/api/v1/does-not-exist")).status_code == 404
        traversal = await c.get("/..%2Fsecret.txt")
        assert "nope" not in traversal.text
