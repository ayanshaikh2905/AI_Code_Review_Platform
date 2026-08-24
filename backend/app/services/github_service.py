import hmac
import hashlib
from typing import List, Dict, Any, Optional
import httpx
from fastapi import HTTPException, status
from app.core.config import settings


class GitHubService:
    def __init__(self, access_token: Optional[str] = None):
        self.access_token = access_token
        self.base_url = settings.GITHUB_API_URL
        self.headers = {
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "AI-Code-Review-Platform/1.0",
        }
        if access_token:
            self.headers["Authorization"] = f"Bearer {access_token}"

    @staticmethod
    def verify_webhook_signature(payload_body: bytes, signature_header: Optional[str], secret: str) -> bool:
        """Verify HMAC SHA256 signature from GitHub webhook header X-Hub-Signature-256."""
        if not signature_header or not signature_header.startswith("sha256="):
            return False
        expected_signature = hmac.new(
            secret.encode("utf-8"), payload_body, hashlib.sha256
        ).hexdigest()
        received_signature = signature_header.split("sha256=")[1]
        return hmac.compare_digest(expected_signature, received_signature)

    async def get_user_repositories(self) -> List[Dict[str, Any]]:
        """Fetch all repositories accessible by authenticated GitHub user."""
        async with httpx.AsyncClient() as client:
            res = await client.get(f"{self.base_url}/user/repos?per_page=100&sort=updated", headers=self.headers)
            if res.status_code != 200:
                raise HTTPException(status_code=res.status_code, detail="Failed to fetch user repositories from GitHub")
            return res.json()

    async def get_repository_pull_requests(self, owner: str, repo: str) -> List[Dict[str, Any]]:
        """Fetch open pull requests for target repository."""
        async with httpx.AsyncClient() as client:
            res = await client.get(f"{self.base_url}/repos/{owner}/{repo}/pulls?state=all&per_page=50", headers=self.headers)
            if res.status_code != 200:
                raise HTTPException(status_code=res.status_code, detail="Failed to fetch pull requests from GitHub")
            return res.json()

    async def get_pull_request_diff(self, owner: str, repo: str, pull_number: int) -> str:
        """Fetch raw unified diff string for a pull request."""
        diff_headers = self.headers.copy()
        diff_headers["Accept"] = "application/vnd.github.v3.diff"
        async with httpx.AsyncClient() as client:
            res = await client.get(f"{self.base_url}/repos/{owner}/{repo}/pulls/{pull_number}", headers=diff_headers)
            if res.status_code != 200:
                raise HTTPException(status_code=res.status_code, detail="Failed to fetch pull request diff from GitHub")
            return res.text

    async def post_inline_pr_comment(
        self,
        owner: str,
        repo: str,
        pull_number: int,
        commit_id: str,
        path: str,
        line: int,
        body: str,
        side: str = "RIGHT",
    ) -> Dict[str, Any]:
        """Post inline review comment on specific line in GitHub Pull Request."""
        payload = {
            "body": body,
            "commit_id": commit_id,
            "path": path,
            "line": line,
            "side": side,
        }
        async with httpx.AsyncClient() as client:
            res = await client.post(
                f"{self.base_url}/repos/{owner}/{repo}/pulls/{pull_number}/comments",
                headers=self.headers,
                json=payload,
            )
            if res.status_code not in (200, 201):
                raise HTTPException(
                    status_code=res.status_code,
                    detail=f"Failed to post GitHub inline comment: {res.text}",
                )
            return res.json()

    async def post_pr_review_summary(
        self,
        owner: str,
        repo: str,
        pull_number: int,
        event: str,  # "COMMENT" | "APPROVE" | "REQUEST_CHANGES"
        body: str,
    ) -> Dict[str, Any]:
        """Post top-level review summary on GitHub Pull Request."""
        payload = {
            "body": body,
            "event": event,
        }
        async with httpx.AsyncClient() as client:
            res = await client.post(
                f"{self.base_url}/repos/{owner}/{repo}/pulls/{pull_number}/reviews",
                headers=self.headers,
                json=payload,
            )
            if res.status_code not in (200, 201):
                raise HTTPException(
                    status_code=res.status_code,
                    detail=f"Failed to post GitHub PR review summary: {res.text}",
                )
            return res.json()
