"""Mapping GitHub pull-request payloads onto our PullRequest model."""

from typing import Any

from app.models.pull_request import PRState, PullRequest
from app.models.repository import Repository
from app.repositories.pr_repository import PullRequestRepository


def _state_from_github(gh_pr: dict[str, Any]) -> PRState:
    if gh_pr.get("state") == "open":
        return PRState.OPEN
    return PRState.MERGED if gh_pr.get("merged_at") or gh_pr.get("merged") else PRState.CLOSED


async def upsert_pull_request(
    pr_repo: PullRequestRepository, repository: Repository, gh_pr: dict[str, Any]
) -> PullRequest:
    """Create or update a PullRequest from a GitHub REST/webhook `pull_request` object."""
    fields: dict[str, Any] = {
        "title": gh_pr["title"][:512],
        "description": gh_pr.get("body"),
        "state": _state_from_github(gh_pr),
        "head_branch": gh_pr["head"]["ref"],
        "base_branch": gh_pr["base"]["ref"],
        "head_sha": gh_pr["head"]["sha"],
        "base_sha": gh_pr["base"]["sha"],
        "author_github_username": (gh_pr.get("user") or {}).get("login", "unknown"),
        "author_avatar_url": (gh_pr.get("user") or {}).get("avatar_url"),
        "diff_url": gh_pr.get("diff_url"),
    }
    # The list endpoint omits change stats; the single-PR endpoint and webhooks include them.
    for stat in ("additions", "deletions", "changed_files"):
        if isinstance(gh_pr.get(stat), int):
            fields[stat] = gh_pr[stat]

    existing = await pr_repo.get_by_github_pr_id(gh_pr["id"])
    if existing:
        return await pr_repo.update(existing, fields)

    return await pr_repo.create(
        PullRequest(
            repository_id=repository.id,
            github_pr_number=gh_pr["number"],
            github_pr_id=gh_pr["id"],
            **fields,
        )
    )
