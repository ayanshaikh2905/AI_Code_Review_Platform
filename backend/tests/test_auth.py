from httpx import AsyncClient

REGISTER = "/api/v1/auth/register"
LOGIN = "/api/v1/auth/login"
REFRESH = "/api/v1/auth/refresh"
LOGOUT = "/api/v1/auth/logout"


async def _register_and_login(client: AsyncClient, email="dev@example.com", password="s3cure-passw0rd"):
    assert (await client.post(REGISTER, json={"email": email, "password": password})).status_code == 201
    res = await client.post(LOGIN, json={"email": email, "password": password})
    assert res.status_code == 200
    return res.json()


async def test_register_login_and_profile(client: AsyncClient):
    tokens = await _register_and_login(client, email="Dev@Example.com")
    assert tokens["token_type"] == "bearer"

    me = await client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {tokens['access_token']}"})
    assert me.status_code == 200
    assert me.json()["email"] == "dev@example.com"
    assert me.json()["github_connected"] is False
    assert "hashed_password" not in me.json()


async def test_register_rejects_duplicates_and_weak_passwords(client: AsyncClient):
    await _register_and_login(client)
    dup = await client.post(REGISTER, json={"email": "dev@example.com", "password": "another-pass"})
    assert dup.status_code == 409

    weak = await client.post(REGISTER, json={"email": "new@example.com", "password": "short"})
    assert weak.status_code == 422


async def test_login_rejects_bad_credentials(client: AsyncClient):
    await _register_and_login(client)
    wrong_pw = await client.post(LOGIN, json={"email": "dev@example.com", "password": "wrong-password"})
    unknown = await client.post(LOGIN, json={"email": "nobody@example.com", "password": "whatever-123"})
    assert wrong_pw.status_code == unknown.status_code == 401
    assert wrong_pw.json()["detail"] == unknown.json()["detail"]  # no user enumeration


async def test_refresh_rotates_and_detects_reuse(client: AsyncClient):
    tokens = await _register_and_login(client)

    rotated = await client.post(REFRESH, json={"refresh_token": tokens["refresh_token"]})
    assert rotated.status_code == 200
    new_tokens = rotated.json()
    assert new_tokens["refresh_token"] != tokens["refresh_token"]

    # Replaying the old refresh token is treated as theft...
    replay = await client.post(REFRESH, json={"refresh_token": tokens["refresh_token"]})
    assert replay.status_code == 401
    # ...and revokes every session, including the legitimately rotated one.
    after = await client.post(REFRESH, json={"refresh_token": new_tokens["refresh_token"]})
    assert after.status_code == 401


async def test_logout_revokes_refresh_token(client: AsyncClient):
    tokens = await _register_and_login(client)
    assert (await client.post(LOGOUT, json={"refresh_token": tokens["refresh_token"]})).status_code == 204
    assert (await client.post(REFRESH, json={"refresh_token": tokens["refresh_token"]})).status_code == 401


async def test_access_token_cannot_be_used_as_refresh_token(client: AsyncClient):
    tokens = await _register_and_login(client)
    res = await client.post(REFRESH, json={"refresh_token": tokens["access_token"]})
    assert res.status_code == 401


async def test_deactivated_user_token_is_rejected(client: AsyncClient, alice, db_session):
    alice.user.is_active = False
    db_session.add(alice.user)
    await db_session.commit()
    assert (await client.get("/api/v1/users/me", headers=alice.headers)).status_code == 401
