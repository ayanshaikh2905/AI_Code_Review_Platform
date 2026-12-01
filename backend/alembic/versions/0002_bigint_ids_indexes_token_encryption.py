"""Widen GitHub IDs to BIGINT, add missing indexes, encrypt stored GitHub tokens.

GitHub pull-request and review-comment IDs have exceeded the 32-bit range, so INTEGER columns
overflow on insert. The initial migration also omitted most of the indexes (and the unique
constraint on pull_requests.github_pr_id) that the ORM models declare.

Revision ID: 0002_bigint_ids_indexes
Revises: 0001_initial_schema
Create Date: 2026-12-01 00:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002_bigint_ids_indexes"
down_revision: str | None = "0001_initial_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_BIGINT_COLUMNS = [
    ("users", "github_id", True),
    ("organizations", "github_org_id", True),
    ("repositories", "github_repo_id", False),
    ("pull_requests", "github_pr_id", False),
    ("review_comments", "github_comment_id", True),
]

# (index name, table, columns, unique)
_INDEXES = [
    ("ix_organizations_github_org_id", "organizations", ["github_org_id"], True),
    ("ix_organization_members_org_id", "organization_members", ["org_id"], False),
    ("ix_organization_members_user_id", "organization_members", ["user_id"], False),
    ("ix_repositories_owner_id", "repositories", ["owner_id"], False),
    ("ix_repositories_org_id", "repositories", ["org_id"], False),
    ("ix_pull_requests_repository_id", "pull_requests", ["repository_id"], False),
    ("ix_pull_requests_github_pr_number", "pull_requests", ["github_pr_number"], False),
    ("ix_pull_requests_github_pr_id", "pull_requests", ["github_pr_id"], True),
    ("ix_commits_pull_request_id", "commits", ["pull_request_id"], False),
    ("ix_commits_commit_sha", "commits", ["commit_sha"], True),
    ("ix_reviews_pull_request_id", "reviews", ["pull_request_id"], False),
    ("ix_review_comments_review_id", "review_comments", ["review_id"], False),
    ("ix_code_metrics_repository_id", "code_metrics", ["repository_id"], False),
    ("ix_code_metrics_pull_request_id", "code_metrics", ["pull_request_id"], False),
    ("ix_code_metrics_file_path", "code_metrics", ["file_path"], False),
    ("ix_code_embeddings_repository_id", "code_embeddings", ["repository_id"], False),
    ("ix_code_embeddings_file_path", "code_embeddings", ["file_path"], False),
    ("ix_notifications_user_id", "notifications", ["user_id"], False),
    ("ix_audit_logs_user_id", "audit_logs", ["user_id"], False),
    ("ix_audit_logs_org_id", "audit_logs", ["org_id"], False),
    ("ix_audit_logs_action", "audit_logs", ["action"], False),
    ("ix_api_keys_user_id", "api_keys", ["user_id"], False),
    ("ix_api_keys_key_prefix", "api_keys", ["key_prefix"], False),
    ("ix_user_sessions_user_id", "user_sessions", ["user_id"], False),
    ("ix_user_sessions_refresh_token_hash", "user_sessions", ["refresh_token_hash"], True),
]


def upgrade() -> None:
    for table, column, nullable in _BIGINT_COLUMNS:
        op.alter_column(table, column, type_=sa.BigInteger(), existing_type=sa.Integer(), existing_nullable=nullable)

    op.alter_column(
        "users",
        "github_access_token",
        type_=sa.String(length=1024),
        existing_type=sa.String(length=512),
        existing_nullable=True,
    )

    for name, table, columns, unique in _INDEXES:
        op.create_index(name, table, columns, unique=unique)

    # Encrypt any GitHub tokens that were stored in plaintext by earlier versions.
    if op.get_context().as_sql:  # offline (--sql) mode has no rows to transform
        return
    from app.core.crypto import encrypt_str

    conn = op.get_bind()
    rows = conn.execute(sa.text("SELECT id, github_access_token FROM users WHERE github_access_token IS NOT NULL"))
    for user_id, token in rows.fetchall():
        conn.execute(
            sa.text("UPDATE users SET github_access_token = :token WHERE id = :id"),
            {"token": encrypt_str(token), "id": user_id},
        )


def downgrade() -> None:
    # Encrypted tokens cannot be meaningfully restored to plaintext columns; clear them instead.
    op.execute("UPDATE users SET github_access_token = NULL")

    for name, table, _columns, _unique in reversed(_INDEXES):
        op.drop_index(name, table_name=table)

    op.alter_column(
        "users",
        "github_access_token",
        type_=sa.String(length=512),
        existing_type=sa.String(length=1024),
        existing_nullable=True,
    )
    for table, column, nullable in _BIGINT_COLUMNS:
        op.alter_column(table, column, type_=sa.Integer(), existing_type=sa.BigInteger(), existing_nullable=nullable)
