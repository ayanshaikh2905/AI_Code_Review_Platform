from httpx import AsyncClient

from app.models.review import Review, ReviewComment, ReviewStatus, SuggestionCategory, SuggestionSeverity


async def test_trigger_queues_review_and_deduplicates(client: AsyncClient, alice, queued_reviews):
    first = await client.post("/api/v1/reviews/trigger", json={"pull_request_id": alice.pr.id}, headers=alice.headers)
    assert first.status_code == 202
    review_id = first.json()["review_id"]
    assert queued_reviews == [review_id]

    again = await client.post("/api/v1/reviews/trigger", json={"pull_request_id": alice.pr.id}, headers=alice.headers)
    assert again.status_code == 200
    assert again.json()["review_id"] == review_id
    assert queued_reviews == [review_id]  # no duplicate job


async def test_trigger_reports_unavailable_queue(client: AsyncClient, alice, monkeypatch):
    from app.workers.tasks import review_tasks

    def boom(_):
        raise ConnectionError("broker down")

    monkeypatch.setattr(review_tasks.run_ai_code_review, "delay", boom)
    res = await client.post("/api/v1/reviews/trigger", json={"pull_request_id": alice.pr.id}, headers=alice.headers)
    assert res.status_code == 503

    reviews = (await client.get(f"/api/v1/reviews/pr/{alice.pr.id}", headers=alice.headers)).json()
    assert reviews[0]["status"] == "failed"


async def test_review_listing_serializes_breaking_changes_list(client: AsyncClient, alice, db_session):
    review = Review(
        pull_request_id=alice.pr.id,
        commit_sha=alice.pr.head_sha,
        status=ReviewStatus.COMPLETED,
        overall_score=88.0,
        breaking_changes=["Removed /v1/login"],
    )
    db_session.add(review)
    await db_session.flush()
    db_session.add(
        ReviewComment(
            review_id=review.id,
            file_path="app/auth.py",
            line_number=12,
            category=SuggestionCategory.SECURITY,
            severity=SuggestionSeverity.HIGH,
            title="Missing rate limit",
            comment_body="Add rate limiting",
        )
    )
    await db_session.commit()

    res = await client.get(f"/api/v1/reviews/pr/{alice.pr.id}", headers=alice.headers)
    assert res.status_code == 200
    body = res.json()[0]
    assert body["breaking_changes"] == ["Removed /v1/login"]
    assert body["comments"][0]["severity"] == "high"
