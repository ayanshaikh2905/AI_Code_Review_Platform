import json

import pytest
from sqlalchemy.future import select

from app.ai_engine.analyzer import AICodeReviewAnalyzer
from app.ai_engine.providers import BaseLLMProvider
from app.core.exceptions import GitHubAPIError
from app.models.review import Review, ReviewComment, ReviewStatus, RiskLevel

DIFF = """diff --git a/app/db.py b/app/db.py
index 1111111..2222222 100644
--- a/app/db.py
+++ b/app/db.py
@@ -1,3 +1,5 @@
 import sqlite3
-def get(name):
+def get(name, conn):
+    query = "SELECT * FROM users WHERE name = '" + name + "'"
+    return conn.execute(query)
 # end
"""


class FakeGitHub:
    instances: list["FakeGitHub"] = []
    fail_review = False

    def __init__(self, access_token=None):
        self.access_token = access_token
        self.reviews: list[dict] = []
        FakeGitHub.instances.append(self)

    async def get_pull_request_diff(self, owner, repo, number):
        return DIFF

    async def create_review(self, owner, repo, number, *, commit_id, body, event="COMMENT", comments=None):
        if self.fail_review and comments:
            raise GitHubAPIError("Unprocessable", upstream_status=422)
        self.reviews.append({"body": body, "comments": comments or []})
        return {"id": 1}


class FakeLLM(BaseLLMProvider):
    name, model = "fake", "reviewer"

    def __init__(self, payload):
        self.payload = payload
        self.prompts: list[str] = []

    async def generate_completion(self, prompt, system_prompt=None, temperature=0.2, json_mode=False):
        self.prompts.append(prompt)
        return self.payload if isinstance(self.payload, str) else json.dumps(self.payload)


LLM_RESULT = {
    "overall_score": 140,  # out of range: must be clamped
    "security_score": 35,
    "performance_score": 80,
    "maintainability_score": 70,
    "technical_debt_hours": 2.5,
    "risk_level": "low",  # static critical finding must raise this
    "executive_summary": "Introduces SQL built by string concatenation.",
    "breaking_changes": ["get() now requires a connection argument"],
    "inline_comments": [
        {
            "file_path": "app/db.py",
            "line_number": 2,
            "category": "refactor",
            "severity": "low",
            "title": "Add type hints",
            "comment_body": "Annotate parameters.",
            "suggested_fix": "def get(name: str, conn) -> list:",
        },
        {"file_path": "does/not/exist.py", "line_number": 1, "title": "Hallucinated", "comment_body": "x"},
    ],
}


@pytest.fixture(autouse=True)
def _reset_fake_github():
    FakeGitHub.instances = []
    FakeGitHub.fail_review = False


async def _pending_review(db, pr) -> Review:
    review = Review(pull_request_id=pr.id, commit_sha=pr.head_sha, status=ReviewStatus.PENDING)
    db.add(review)
    await db.commit()
    return review


async def test_successful_review_pipeline(db_session, alice):
    review = await _pending_review(db_session, alice.pr)
    llm = FakeLLM(LLM_RESULT)

    result = await AICodeReviewAnalyzer(db_session, llm_provider=llm, github_service_cls=FakeGitHub).run_review(
        review.id
    )

    assert result.status == ReviewStatus.COMPLETED
    assert result.overall_score == 100.0
    assert result.security_score == 35.0
    assert result.risk_level == RiskLevel.HIGH
    assert result.breaking_changes == ["get() now requires a connection argument"]
    assert result.ai_model_used == "fake:reviewer"

    # The prompt carries real new-file line numbers for added lines.
    assert "+    3 |" in llm.prompts[0]

    comments = (
        (await db_session.execute(select(ReviewComment).where(ReviewComment.review_id == review.id))).scalars().all()
    )
    titles = {c.title for c in comments}
    assert "Potential SQL Injection" in titles  # static scanner, on the correct line
    assert "Add type hints" in titles
    assert "Hallucinated" not in titles
    sqli = next(c for c in comments if c.title == "Potential SQL Injection")
    assert (sqli.file_path, sqli.line_number) == ("app/db.py", 3)

    # PR stats are filled from the diff.
    assert (alice.pr.additions, alice.pr.deletions, alice.pr.changed_files) == (3, 1, 1)

    # One batched review posted to GitHub with only diff-anchored comments.
    posted = FakeGitHub.instances[0].reviews
    assert len(posted) == 1
    assert {c["path"] for c in posted[0]["comments"]} == {"app/db.py"}
    assert all(c.is_posted_to_github for c in comments)


async def test_falls_back_to_summary_when_inline_comments_rejected(db_session, alice):
    FakeGitHub.fail_review = True
    review = await _pending_review(db_session, alice.pr)
    await AICodeReviewAnalyzer(db_session, llm_provider=FakeLLM(LLM_RESULT), github_service_cls=FakeGitHub).run_review(
        review.id
    )
    posted = FakeGitHub.instances[0].reviews
    assert len(posted) == 1 and posted[0]["comments"] == []


async def test_malformed_llm_output_fails_instead_of_fabricating_scores(db_session, alice):
    review = await _pending_review(db_session, alice.pr)
    result = await AICodeReviewAnalyzer(
        db_session, llm_provider=FakeLLM("I think the code looks fine!"), github_service_cls=FakeGitHub
    ).run_review(review.id)

    assert result.status == ReviewStatus.FAILED
    assert "not valid JSON" in result.error_message
    assert result.overall_score is None


async def test_missing_github_connection_fails_cleanly(db_session, alice):
    alice.user.github_access_token = None
    db_session.add(alice.user)
    review = await _pending_review(db_session, alice.pr)

    result = await AICodeReviewAnalyzer(
        db_session, llm_provider=FakeLLM(LLM_RESULT), github_service_cls=FakeGitHub
    ).run_review(review.id)
    assert result.status == ReviewStatus.FAILED
    assert "GitHub" in result.error_message
    assert FakeGitHub.instances == []
