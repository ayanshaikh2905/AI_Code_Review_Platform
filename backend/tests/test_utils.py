import pytest

from app.ai_engine.json_utils import extract_json_object
from app.core.crypto import decrypt_str, encrypt_str
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_access_token,
    decode_refresh_token,
    get_password_hash,
    verify_password,
)
from app.services.github_service import GitHubService


@pytest.mark.parametrize(
    "raw",
    [
        '{"a": 1}',
        '```json\n{"a": 1}\n```',
        '```\n{"a": 1}\n```',
        'Sure! Here is the review:\n{"a": 1}\nHope that helps.',
    ],
)
def test_extract_json_object_variants(raw):
    assert extract_json_object(raw) == {"a": 1}


@pytest.mark.parametrize("raw", ["", "no json here", "[1, 2, 3]", "{broken"])
def test_extract_json_object_failures(raw):
    assert extract_json_object(raw) is None


def test_password_hashing_roundtrip_and_long_passwords():
    hashed = get_password_hash("correct-horse")
    assert verify_password("correct-horse", hashed)
    assert not verify_password("wrong", hashed)
    assert not verify_password("anything", "not-a-bcrypt-hash")
    # bcrypt's 72-byte limit must never raise
    assert verify_password("x" * 200, get_password_hash("x" * 200))


def test_jwt_types_are_not_interchangeable():
    access, refresh = create_access_token("user-1"), create_refresh_token("user-1")
    assert decode_access_token(access)["sub"] == "user-1"
    assert decode_refresh_token(refresh)["sub"] == "user-1"
    assert decode_access_token(refresh) is None
    assert decode_refresh_token(access) is None
    assert decode_access_token("garbage") is None


def test_token_encryption_roundtrip():
    secret = "gho_abcdefghijklmnopqrstuvwxyz0123456789"
    ciphertext = encrypt_str(secret)
    assert secret not in ciphertext
    assert decrypt_str(ciphertext) == secret
    assert decrypt_str("legacy-plaintext-token") is None


def test_webhook_signature_verification():
    import hashlib
    import hmac

    body = b'{"ok": true}'
    good = "sha256=" + hmac.new(b"s3cret", body, hashlib.sha256).hexdigest()
    assert GitHubService.verify_webhook_signature(body, good, "s3cret")
    assert not GitHubService.verify_webhook_signature(body, good, "other")
    assert not GitHubService.verify_webhook_signature(body, None, "s3cret")
    assert not GitHubService.verify_webhook_signature(body, good.replace("sha256=", "sha1="), "s3cret")
