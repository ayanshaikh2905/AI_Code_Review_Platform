import hashlib
import hmac
from typing import Any, Literal

import httpx

from app.core.config import settings
from app.core.exceptions import GitHubAPIError

ReviewEvent = Literal["COMMENT", "APPROVE", "REQUEST_CHANGES"]

_TIMEOUT = httpx.Timeout(20.0, connect=5.0)


class GitHubService:
    """Thin async client for the subset of the GitHub REST API this platform needs."""

    def __init__(self, access_token: str | None = None, *, transport: httpx.AsyncBaseTransport | None = None):
        self.base_url = settings.GITHUB_API_URL.rstrip("/")
        self._transport = transport
        self.headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": f"AI-Code-Review-Platform/{settings.VERSION}",
        }
        if access_token:
            self.headers["Authorization"] = f"Bearer {access_token}"

    # --- Webhooks ---------------------------------------------------------
    @staticmethod
    def verify_webhook_signature(payload_body: bytes, signature_header: str | None, secret: str) -> bool:
        """Validate the `X-Hub-Signature-256` HMAC header GitHub sends with each webhook."""
        if not signature_header or not signature_header.startswith("sha256="):
            return False
        expected = hmac.new(secret.encode("utf-8"), payload_body, hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected, signature_header.removeprefix("sha256="))

    # --- HTTP plumbing ----------------------------------------------------
    def _client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(
            base_url=self.base_url, headers=self.headers, timeout=_TIMEOUT, transport=self._transport
        )

    async def _request(self, method: str, path: str, *, accept: str | None = None, **kwargs: Any) -> httpx.Response:
        headers = {"Accept": accept} if accept else None
        try:
            async with self._client() as client:
                res = await client.request(method, path, headers=headers, **kwargs)
        except httpx.HTTPError as exc:
            raise GitHubAPIError(f"Could not reach GitHub: {exc.__class__.__name__}") from exc

        if res.status_code >= 400:
            message = "GitHub API request failed"
            try:
                message = res.json().get("message", message)
            except ValueError:
                pass
            if res.status_code == 401:
                message = "GitHub authorization expired or was revoked. Please reconnect your GitHub account."
            raise GitHubAPIError(f"{message} ({res.status_code})", upstream_status=res.status_code)
        return res

    # --- Repositories & pull requests --------------------------------------
    async def get_user_repositories(self, max_pages: int = 5) -> list[dict[str, Any]]:
        repos: list[dict[str, Any]] = []
        for page in range(1, max_pages + 1):
            res = await self._request("GET", "/user/repos", params={"per_page": 100, "page": page, "sort": "updated"})
            batch = res.json()
            repos.extend(batch)
            if len(batch) < 100:
                break
        return repos

    async def get_repository_pull_requests(
        self, owner: str, repo: str, state: str = "all", per_page: int = 50
    ) -> list[dict[str, Any]]:
        res = await self._request(
            "GET", f"/repos/{owner}/{repo}/pulls", params={"state": state, "per_page": per_page, "sort": "updated"}
        )
        return res.json()

    async def get_pull_request_diff(self, owner: str, repo: str, pull_number: int) -> str:
        res = await self._request(
            "GET", f"/repos/{owner}/{repo}/pulls/{pull_number}", accept="application/vnd.github.diff"
        )
        return res.text

    async def create_review(
        self,
        owner: str,
        repo: str,
        pull_number: int,
        *,
        commit_id: str,
        body: str,
        event: ReviewEvent = "COMMENT",
        comments: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """Submit a review with an optional batch of inline comments in a single API call.

        Each comment: {"path": str, "line": int, "side": "RIGHT", "body": str}. GitHub rejects the
        whole request (422) if any comment targets a line outside the diff, so callers must filter.
        """
        payload: dict[str, Any] = {"commit_id": commit_id, "body": body, "event": event}
        if comments:
            payload["comments"] = comments
        res = await self._request("POST", f"/repos/{owner}/{repo}/pulls/{pull_number}/reviews", json=payload)
        return res.json()


async def exchange_oauth_code(code: str) -> str:
    """Exchange a GitHub OAuth authorization code for an access token."""
    data = {"client_id": settings.GITHUB_CLIENT_ID, "client_secret": settings.GITHUB_CLIENT_SECRET, "code": code}
    if settings.GITHUB_OAUTH_REDIRECT_URI:
        data["redirect_uri"] = settings.GITHUB_OAUTH_REDIRECT_URI
    try:
        async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
            res = await client.post(
                f"{settings.GITHUB_OAUTH_URL}/access_token", headers={"Accept": "application/json"}, data=data
            )
    except httpx.HTTPError as exc:
        raise GitHubAPIError("Could not reach GitHub to complete sign-in") from exc

    body = res.json() if res.headers.get("content-type", "").startswith("application/json") else {}
    token = body.get("access_token")
    if res.status_code != 200 or not token:
        reason = body.get("error_description") or body.get("error") or "unknown error"
        raise GitHubAPIError(f"GitHub sign-in failed: {reason}", upstream_status=400)
    return token
