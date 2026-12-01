"""Every resource endpoint must be scoped to the caller's own repositories."""

from httpx import AsyncClient

from app.models.review import Review, ReviewStatus


async def test_users_cannot_read_each_others_resources(client: AsyncClient, alice, bob, db_session):
    review = Review(pull_request_id=alice.pr.id, commit_sha=alice.pr.head_sha, status=ReviewStatus.COMPLETED)
    db_session.add(review)
    await db_session.commit()

    forbidden_gets = [
        f"/api/v1/repos/{alice.repo.id}",
        f"/api/v1/pull-requests/repo/{alice.repo.id}",
        f"/api/v1/pull-requests/{alice.pr.id}",
        f"/api/v1/reviews/pr/{alice.pr.id}",
        f"/api/v1/reviews/{review.id}",
    ]
    for path in forbidden_gets:
        assert (await client.get(path, headers=bob.headers)).status_code == 404, path
        # sanity check: the owner can see it
        assert (await client.get(path, headers=alice.headers)).status_code != 404, path


async def test_users_cannot_mutate_each_others_resources(client: AsyncClient, alice, bob, queued_reviews):
    patch = await client.patch(
        f"/api/v1/repos/{alice.repo.id}", json={"auto_review_enabled": False}, headers=bob.headers
    )
    assert patch.status_code == 404

    trigger = await client.post("/api/v1/reviews/trigger", json={"pull_request_id": alice.pr.id}, headers=bob.headers)
    assert trigger.status_code == 404
    assert queued_reviews == []

    delete = await client.delete(f"/api/v1/repos/{alice.repo.id}", headers=bob.headers)
    assert delete.status_code == 404


async def test_dashboard_is_scoped_to_user(client: AsyncClient, alice, bob):
    data = (await client.get("/api/v1/analytics/dashboard", headers=bob.headers)).json()
    assert data["total_repositories"] == 1
    assert data["total_pull_requests"] == 1
