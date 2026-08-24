import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_health_check_endpoint(client: AsyncClient):
    response = await client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "version" in data


@pytest.mark.asyncio
async def test_github_oauth_url_endpoint(client: AsyncClient):
    response = await client.get("/api/v1/auth/github/url")
    assert response.status_code == 200
    data = response.json()
    assert "url" in data
    assert "github.com/login/oauth/authorize" in data["url"]


@pytest.mark.asyncio
async def test_generate_unit_tests_endpoint(client: AsyncClient, auth_headers: dict):
    payload = {
        "code_snippet": "def add(a, b): return a + b",
        "framework": "pytest",
        "language": "python",
    }
    response = await client.post("/api/v1/generator/test", json=payload, headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert "test_code" in data
    assert data["framework"] == "pytest"
