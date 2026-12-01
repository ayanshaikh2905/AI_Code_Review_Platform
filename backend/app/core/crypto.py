"""Symmetric encryption for secrets stored in the database (e.g. GitHub OAuth tokens)."""

import base64
import hashlib
from functools import lru_cache

from cryptography.fernet import Fernet, InvalidToken
from sqlalchemy import String
from sqlalchemy.types import TypeDecorator

from app.core.config import settings
from app.core.logging import logger


@lru_cache(maxsize=1)
def _fernet() -> Fernet:
    if settings.TOKEN_ENCRYPTION_KEY:
        return Fernet(settings.TOKEN_ENCRYPTION_KEY.encode())
    # Derive a stable key from SECRET_KEY so local setups work without extra configuration.
    digest = hashlib.sha256(f"token-encryption:{settings.SECRET_KEY}".encode()).digest()
    return Fernet(base64.urlsafe_b64encode(digest))


def encrypt_str(value: str) -> str:
    return _fernet().encrypt(value.encode("utf-8")).decode("utf-8")


def decrypt_str(value: str) -> str | None:
    """Decrypt a value; returns None if it cannot be decrypted (e.g. key rotated)."""
    try:
        return _fernet().decrypt(value.encode("utf-8")).decode("utf-8")
    except (InvalidToken, ValueError):
        logger.warning("encrypted_value_unreadable")
        return None


class EncryptedString(TypeDecorator):
    """A String column that is transparently Fernet-encrypted at rest.

    If a stored value cannot be decrypted (legacy plaintext or a rotated key) it reads as None,
    which forces the user to reconnect rather than leaking or crashing.
    """

    impl = String
    cache_ok = True

    def process_bind_param(self, value: str | None, dialect) -> str | None:
        if value is None:
            return None
        return encrypt_str(value)

    def process_result_value(self, value: str | None, dialect) -> str | None:
        if value is None:
            return None
        return decrypt_str(value)
