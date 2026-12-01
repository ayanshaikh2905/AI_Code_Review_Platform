import hashlib
import hmac
import json

import pytest
from httpx import AsyncClient

from app.core.config import settings

SECRET = "whsec-test-0123456789"
URL = "/api/v1/webhooks/github"


@pytest.fixture
def webhook_secret(monkeypatch):
    monkeypatch.setattr(settings, "GITHUB_WEBHOOK_SECRET", SECRET)


def _sign(body: bytes, secret: str = SECRET) -> str:
    return "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()


def _pr_event(full_name: str, action: str = "opened", pr_id: int = 4_000_000_001) -> bytes:
    return json.dumps(
        {
            "action": action,
            "number": 42,
            "repository": {"full_name": full_name},
            "pull_request": {
                "id": pr_id,
                "number": 42,
                "title": "Refactor auth",
                "body": "Details",
                "state": "open",
                "draft": False,
                "user": {"login": "octocat", "avatar_url": None},
                "head": {"ref": "feat", "sha": "c" * 40},
                "base": {"ref": "main", "sha": "d" * 40},
                "additions": 10,
                "deletions": 2,
                "changed_files": 3,
            },
        }
    ).encode()


async def test_webhook_disabled_without_secret(client: AsyncClient):
    res = await client.post(URL, content=b"{}", headers={"X-GitHub-Event": "ping"})
    assert res.status_code == 503


async def test_webhook_rejects_bad_signature(client: AsyncClient, webhook_secret):
    body = b'{"zen": "hi"}'
    for sig in (None, "sha256=deadbeef", _sign(body, "wrong-secret")):
        headers = {"X-GitHub-Event": "ping"}
        if sig:
            headers["X-Hub-Signature-256"] = sig
        assert (await client.post(URL, content=body, headers=headers)).status_code == 401


async def test_webhook_ping(client: AsyncClient, webhook_secret):
    body = b'{"zen": "hi"}'
    res = await client.post(URL, content=body, headers={"X-GitHub-Event": "ping", "X-Hub-Signature-256": _sign(body)})
    assert res.status_code == 202
    assert res.json() == {"status": "pong"}


async def test_pull_request_opened_upserts_and_queues_review(
    client: AsyncClient, webhook_secret, alice, queued_reviews
):
    body = _pr_event(alice.repo.full_name)
    headers = {"X-GitHub-Event": "pull_request", "X-Hub-Signature-256": _sign(body)}
    res = await client.post(URL, content=body, headers=headers)
    assert res.status_code == 202
    assert res.json()["status"] == "review_queued"
    assert len(queued_reviews) == 1

    prs = (await client.get(f"/api/v1/pull-requests/repo/{alice.repo.id}", headers=alice.headers)).json()
    synced = next(p for p in prs if p["github_pr_number"] == 42)
    assert synced["github_pr_id"] == 4_000_000_001
    assert synced["additions"] == 10


async def test_auto_review_disabled_only_syncs(client: AsyncClient, webhook_secret, alice, queued_reviews, db_session):
    alice.repo.auto_review_enabled = False
    db_session.add(alice.repo)
    await db_session.commit()

    body = _pr_event(alice.repo.full_name)
    res = await client.post(
        URL, content=body, headers={"X-GitHub-Event": "pull_request", "X-Hub-Signature-256": _sign(body)}
    )
    assert res.json()["status"] == "synced"
    assert queued_reviews == []


async def test_unknown_repository_is_ignored(client: AsyncClient, webhook_secret, queued_reviews):
    body = _pr_event("someone/else")
    res = await client.post(
        URL, content=body, headers={"X-GitHub-Event": "pull_request", "X-Hub-Signature-256": _sign(body)}
    )
    assert res.json()["status"] == "ignored"
    assert queued_reviews == []
