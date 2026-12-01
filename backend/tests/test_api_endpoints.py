from httpx import AsyncClient

from app.ai_engine.providers import BaseLLMProvider


async def test_liveness(client: AsyncClient):
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert "X-Request-ID" in response.headers
    assert response.headers["X-Content-Type-Options"] == "nosniff"


async def test_github_oauth_url_requires_state_and_includes_it(client: AsyncClient):
    assert (await client.get("/api/v1/auth/github/url")).status_code == 422

    state = "s" * 32
    response = await client.get("/api/v1/auth/github/url", params={"state": state})
    assert response.status_code == 200
    url = response.json()["url"]
    assert url.startswith("https://github.com/login/oauth/authorize?")
    assert f"state={state}" in url
    assert "client_id=test-client-id" in url


async def test_protected_endpoints_require_auth(client: AsyncClient):
    for path in ("/api/v1/users/me", "/api/v1/repos", "/api/v1/analytics/dashboard"):
        assert (await client.get(path)).status_code == 401


class _FakeLLM(BaseLLMProvider):
    name, model = "fake", "test"

    def __init__(self, response: str):
        self.response = response

    async def generate_completion(self, prompt, system_prompt=None, temperature=0.2, json_mode=False):
        assert json_mode
        return self.response


async def test_generate_unit_tests(client: AsyncClient, alice, monkeypatch):
    from app.api.v1.endpoints import generator

    fake = _FakeLLM(
        '```json\n{"test_code": "def test_add():\\n    assert add(1, 2) == 3", '
        '"edge_cases_covered": ["negative numbers"]}\n```'
    )
    monkeypatch.setattr(generator, "get_llm_provider", lambda: fake)

    payload = {"code_snippet": "def add(a, b): return a + b", "framework": "pytest", "language": "python"}
    response = await client.post("/api/v1/generator/test", json=payload, headers=alice.headers)
    assert response.status_code == 200
    data = response.json()
    assert "def test_add" in data["test_code"]
    assert data["edge_cases_covered"] == ["negative numbers"]


async def test_generator_rejects_unusable_llm_output(client: AsyncClient, alice, monkeypatch):
    from app.api.v1.endpoints import generator

    monkeypatch.setattr(generator, "get_llm_provider", lambda: _FakeLLM("sorry, I cannot help"))
    payload = {"code_snippet": "x = 1", "framework": "pytest", "language": "python"}
    response = await client.post("/api/v1/generator/test", json=payload, headers=alice.headers)
    assert response.status_code == 502


async def test_generator_validates_framework(client: AsyncClient, alice):
    payload = {"code_snippet": "x = 1", "framework": "made-up", "language": "python"}
    assert (await client.post("/api/v1/generator/test", json=payload, headers=alice.headers)).status_code == 422


async def test_system_info_exposes_no_secrets(client: AsyncClient, alice):
    response = await client.get("/api/v1/analytics/system", headers=alice.headers)
    assert response.status_code == 200
    body = response.text
    assert "test-client-secret" not in body
    assert response.json()["llm_provider"] in {"ollama", "openai"}


async def test_rate_limiter_returns_429_and_fails_open(monkeypatch):
    from starlette.applications import Starlette
    from starlette.responses import PlainTextResponse
    from starlette.routing import Route

    from app.core import middleware

    class FakePipeline:
        def __init__(self, store):
            self.store = store

        async def __aenter__(self):
            return self

        async def __aexit__(self, *exc):
            return False

        def incr(self, key):
            self.store[key] = self.store.get(key, 0) + 1

        def expire(self, key, ttl):
            pass

        async def execute(self):
            return [max(self.store.values()), True]

    class FakeRedis:
        def __init__(self):
            self.store = {}

        def pipeline(self, transaction=True):
            return FakePipeline(self.store)

    fake = FakeRedis()

    async def get_fake_redis():
        return fake

    monkeypatch.setattr(middleware, "get_redis", get_fake_redis)
    inner = Starlette(routes=[Route("/x", lambda r: PlainTextResponse("ok"))])
    inner.add_middleware(middleware.RateLimitMiddleware, requests_per_minute=2)

    from httpx import ASGITransport
    from httpx import AsyncClient as Client

    async with Client(transport=ASGITransport(app=inner), base_url="http://t") as c:
        assert (await c.get("/x")).status_code == 200
        assert (await c.get("/x")).status_code == 200
        limited = await c.get("/x")
        assert limited.status_code == 429
        assert "Retry-After" in limited.headers

    # Redis outage: requests still succeed (fail open).
    from redis.exceptions import ConnectionError as RedisConnectionError

    async def broken_redis():
        raise RedisConnectionError("down")

    monkeypatch.setattr(middleware, "get_redis", broken_redis)
    inner2 = Starlette(routes=[Route("/x", lambda r: PlainTextResponse("ok"))])
    inner2.add_middleware(middleware.RateLimitMiddleware, requests_per_minute=1)
    async with Client(transport=ASGITransport(app=inner2), base_url="http://t") as c:
        for _ in range(3):
            assert (await c.get("/x")).status_code == 200
