"""Pull-request review pipeline.

    fetch diff -> parse -> static security scan -> LLM review -> persist -> (optionally) post to GitHub

Failures are recorded on the Review row (status=FAILED + error_message) rather than papered over:
the platform never fabricates a diff or a score.
"""

import time
from datetime import UTC, datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload

from app.ai_engine.json_utils import extract_json_object
from app.ai_engine.prompts.code_review import SYSTEM_CODE_REVIEW_PROMPT, build_pr_review_prompt
from app.ai_engine.providers import BaseLLMProvider, get_llm_provider
from app.core.config import settings
from app.core.exceptions import AppError, GitHubAPIError, LLMError
from app.core.logging import logger
from app.models.pull_request import PullRequest
from app.models.repository import Repository
from app.models.review import (
    Review,
    ReviewComment,
    ReviewStatus,
    RiskLevel,
    SuggestionCategory,
    SuggestionSeverity,
)
from app.models.user import User
from app.services.diff_parser import DiffFile, parse_unified_diff, render_diff_for_prompt
from app.services.github_service import GitHubService
from app.services.security_service import SecurityScannerService

_RISK_ORDER = [RiskLevel.LOW, RiskLevel.MEDIUM, RiskLevel.HIGH, RiskLevel.CRITICAL]
_SEVERITY_TO_RISK = {
    SuggestionSeverity.CRITICAL: RiskLevel.HIGH,  # a critical finding makes the PR at least high-risk
    SuggestionSeverity.HIGH: RiskLevel.MEDIUM,
}
_MAX_COMMENTS = 50
_MAX_GITHUB_COMMENTS = 30


def _clamp_score(value: Any) -> float | None:
    try:
        return round(min(100.0, max(0.0, float(value))), 1)
    except (TypeError, ValueError):
        return None


def _parse_enum(enum_cls, value: Any, default):
    try:
        return enum_cls(str(value).strip().lower())
    except ValueError:
        return default


class AICodeReviewAnalyzer:
    def __init__(
        self,
        db: AsyncSession,
        llm_provider: BaseLLMProvider | None = None,
        github_service_cls: type[GitHubService] = GitHubService,
    ):
        self.db = db
        self.llm = llm_provider or get_llm_provider()
        self.github_service_cls = github_service_cls

    async def run_review(self, review_id: str) -> Review:
        review = await self._load_review(review_id)
        if review is None:
            raise ValueError(f"Review {review_id} not found")
        if review.status in (ReviewStatus.COMPLETED, ReviewStatus.FAILED):
            logger.info("review_already_finished", review_id=review_id, status=review.status.value)
            return review

        pr: PullRequest = review.pull_request
        repo: Repository = pr.repository
        owner: User | None = repo.owner

        review.status = ReviewStatus.IN_PROGRESS
        review.ai_model_used = self.llm.model_id
        await self.db.commit()

        started = time.perf_counter()
        log = logger.bind(review_id=review.id, pr_id=pr.id, repo=repo.full_name)
        try:
            await self._execute(review, pr, repo, owner, log)
            review.status = ReviewStatus.COMPLETED
            log.info("review_completed", score=review.overall_score, risk=review.risk_level.value)
        except AppError as exc:
            # Expected failures (GitHub/LLM unavailable, bad model output): record them for the user.
            review.status = ReviewStatus.FAILED
            review.error_message = exc.detail[:2000]
            log.warning("review_failed", error=exc.detail, error_type=type(exc).__name__)
        except Exception:
            review.status = ReviewStatus.FAILED
            review.error_message = "Unexpected internal error while running the review"
            log.exception("review_crashed")
            raise
        finally:
            review.execution_time_seconds = round(time.perf_counter() - started, 2)
            review.completed_at = datetime.now(UTC)
            await self.db.commit()
        return review

    async def _execute(self, review: Review, pr: PullRequest, repo: Repository, owner: User | None, log) -> None:
        token = owner.github_access_token if owner else None
        if not token:
            raise AppError("The repository owner has not connected a GitHub account")

        gh_owner, gh_repo = repo.full_name.split("/", 1)
        github = self.github_service_cls(access_token=token)
        diff_text = await github.get_pull_request_diff(gh_owner, gh_repo, pr.github_pr_number)
        files = [f for f in parse_unified_diff(diff_text) if not f.is_binary]

        # The PR list API omits change stats; fill them from the diff we already have.
        pr.additions = sum(f.additions for f in files)
        pr.deletions = sum(f.deletions for f in files)
        pr.changed_files = len(files)

        static_findings = SecurityScannerService.scan_diff(files)
        prompt_diff, truncated = render_diff_for_prompt(files, settings.LLM_MAX_DIFF_CHARS)
        if not prompt_diff.strip():
            review.executive_summary = "This pull request contains no reviewable text changes."
            review.risk_level = RiskLevel.LOW
            return

        log.info("llm_review_requested", model=self.llm.model_id, truncated=truncated)
        raw = await self.llm.generate_completion(
            prompt=build_pr_review_prompt(pr.title, pr.description or "", prompt_diff, static_findings, truncated),
            system_prompt=SYSTEM_CODE_REVIEW_PROMPT,
            temperature=0.1,
            json_mode=True,
        )
        data = extract_json_object(raw)
        if data is None:
            raise LLMError("The AI model returned a response that was not valid JSON")

        self._apply_scores(review, data)
        comments = self._build_comments(review, static_findings, data.get("inline_comments"), files)
        review.risk_level = self._resolve_risk(data.get("risk_level"), comments)
        self.db.add_all(comments)

        if repo.post_inline_comments:
            await self._publish_to_github(github, gh_owner, gh_repo, pr, review, comments, files, log)

    # ------------------------------------------------------------------------------------------
    async def _load_review(self, review_id: str) -> Review | None:
        result = await self.db.execute(
            select(Review)
            .options(
                selectinload(Review.pull_request).selectinload(PullRequest.repository).selectinload(Repository.owner)
            )
            .where(Review.id == review_id)
        )
        return result.scalars().first()

    @staticmethod
    def _apply_scores(review: Review, data: dict[str, Any]) -> None:
        review.overall_score = _clamp_score(data.get("overall_score"))
        review.security_score = _clamp_score(data.get("security_score"))
        review.performance_score = _clamp_score(data.get("performance_score"))
        review.maintainability_score = _clamp_score(data.get("maintainability_score"))
        try:
            review.technical_debt_hours = round(max(0.0, float(data.get("technical_debt_hours") or 0)), 1)
        except (TypeError, ValueError):
            review.technical_debt_hours = None
        summary = data.get("executive_summary")
        review.executive_summary = str(summary)[:5000] if summary else None
        breaking = data.get("breaking_changes")
        review.breaking_changes = [str(b)[:500] for b in breaking if b][:20] if isinstance(breaking, list) else []

    @staticmethod
    def _build_comments(
        review: Review,
        static_findings: list[dict[str, Any]],
        llm_comments: Any,
        files: list[DiffFile],
    ) -> list[ReviewComment]:
        known_paths = {f.path for f in files}
        items = list(static_findings)
        if isinstance(llm_comments, list):
            items.extend(c for c in llm_comments if isinstance(c, dict))

        seen: set[tuple[str, int | None, str]] = set()
        comments: list[ReviewComment] = []
        for item in items:
            path = str(item.get("file_path") or "").strip()
            if path not in known_paths:
                continue  # drop hallucinated file paths
            try:
                line = int(item["line_number"]) if item.get("line_number") is not None else None
            except (TypeError, ValueError):
                line = None
            title = str(item.get("title") or "Review suggestion")[:255]
            key = (path, line, title.lower())
            if key in seen:
                continue
            seen.add(key)

            body = str(item.get("comment_body") or title)
            fix = item.get("suggested_fix")
            comments.append(
                ReviewComment(
                    review_id=review.id,
                    file_path=path[:512],
                    line_number=line,
                    side="RIGHT",
                    category=_parse_enum(SuggestionCategory, item.get("category"), SuggestionCategory.BUG),
                    severity=_parse_enum(SuggestionSeverity, item.get("severity"), SuggestionSeverity.MEDIUM),
                    title=title,
                    comment_body=body[:10_000],
                    code_snippet=(str(item["code_snippet"])[:2000] if item.get("code_snippet") else None),
                    suggested_fix=(str(fix)[:5000] if fix and str(fix).lower() != "null" else None),
                    is_posted_to_github=False,
                )
            )
            if len(comments) >= _MAX_COMMENTS:
                break
        return comments

    @staticmethod
    def _resolve_risk(llm_risk: Any, comments: list[ReviewComment]) -> RiskLevel:
        risk = _parse_enum(RiskLevel, llm_risk, RiskLevel.LOW)
        for comment in comments:
            floor = _SEVERITY_TO_RISK.get(comment.severity)
            if floor and _RISK_ORDER.index(floor) > _RISK_ORDER.index(risk):
                risk = floor
        return risk

    @staticmethod
    def _review_body(review: Review) -> str:
        def fmt(v: float | None) -> str:
            return "n/a" if v is None else f"{v:g}/100"

        lines = [
            "## 🤖 AI Code Review",
            "",
            f"**Risk:** `{review.risk_level.value}` · **Overall:** {fmt(review.overall_score)} · "
            f"**Security:** {fmt(review.security_score)} · **Performance:** {fmt(review.performance_score)} · "
            f"**Maintainability:** {fmt(review.maintainability_score)}",
        ]
        if review.executive_summary:
            lines += ["", review.executive_summary]
        if review.breaking_changes:
            lines += ["", "**Potential breaking changes:**", *[f"- {b}" for b in review.breaking_changes]]
        lines += ["", f"<sub>Generated by {review.ai_model_used}</sub>"]
        return "\n".join(lines)

    async def _publish_to_github(
        self,
        github: GitHubService,
        owner: str,
        repo: str,
        pr: PullRequest,
        review: Review,
        comments: list[ReviewComment],
        files: list[DiffFile],
        log,
    ) -> None:
        commentable = {f.path: f.commentable_new_lines() for f in files}
        anchored = [c for c in comments if c.line_number and c.line_number in commentable.get(c.file_path, set())]
        anchored.sort(key=lambda c: list(SuggestionSeverity).index(c.severity))
        anchored = anchored[:_MAX_GITHUB_COMMENTS]

        def to_payload(c: ReviewComment) -> dict[str, Any]:
            body = f"**[{c.severity.value.upper()}] {c.title}**\n\n{c.comment_body}"
            if c.suggested_fix:
                body += f"\n\n```suggestion\n{c.suggested_fix}\n```"
            return {"path": c.file_path, "line": c.line_number, "side": "RIGHT", "body": body}

        body = self._review_body(review)
        try:
            await github.create_review(
                owner,
                repo,
                pr.github_pr_number,
                commit_id=pr.head_sha,
                body=body,
                comments=[to_payload(c) for c in anchored],
            )
            for c in anchored:
                c.is_posted_to_github = True
        except GitHubAPIError as exc:
            log.warning("github_inline_review_failed", error=exc.detail)
            if not anchored:
                return
            # Most often a 422 because the PR moved on; fall back to a summary-only review.
            try:
                await github.create_review(owner, repo, pr.github_pr_number, commit_id=pr.head_sha, body=body)
            except GitHubAPIError as exc2:
                log.warning("github_summary_review_failed", error=exc2.detail)
