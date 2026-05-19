"""Fast tests for auth primitives — hashing + JWT.

These don't need a database, network, or running app: they verify the
cryptographic primitives directly. Anything DB-touching lives in the
integration suite (test_auth_routes.py).
"""

from __future__ import annotations

from datetime import timedelta

import jwt
import pytest

from apps.api.auth.hashing import hash_password, verify_password
from apps.api.auth.jwt import (
    InvalidTokenError,
    create_access_token,
    decode_token,
)
from apps.api.config import get_settings


# --- hashing --------------------------------------------------------------

@pytest.mark.fast
def test_hash_then_verify_roundtrip() -> None:
    h = hash_password("correct horse battery staple")
    assert verify_password("correct horse battery staple", h)


@pytest.mark.fast
def test_wrong_password_rejected() -> None:
    h = hash_password("right password")
    assert not verify_password("wrong password", h)


@pytest.mark.fast
def test_hash_is_not_plaintext() -> None:
    """Sanity: hash output must not contain the password."""
    plain = "supersecret123"
    h = hash_password(plain)
    assert plain not in h
    assert h.startswith("$2b$")  # bcrypt identifier


@pytest.mark.fast
def test_verify_handles_malformed_hash_without_raising() -> None:
    """Corrupt DB row shouldn't 500 — verify must return False, not raise."""
    assert verify_password("anything", "not-a-bcrypt-hash") is False
    assert verify_password("anything", "") is False


# --- JWT ------------------------------------------------------------------

@pytest.mark.fast
def test_create_then_decode_roundtrip() -> None:
    token = create_access_token(user_id=42)
    assert decode_token(token) == 42


@pytest.mark.fast
def test_expired_token_rejected() -> None:
    token = create_access_token(user_id=7, expires_delta=timedelta(seconds=-1))
    with pytest.raises(InvalidTokenError):
        decode_token(token)


@pytest.mark.fast
def test_tampered_token_rejected() -> None:
    token = create_access_token(user_id=1)
    # Flip a character in the payload section — signature must fail.
    parts = token.split(".")
    tampered = ".".join([parts[0], parts[1][:-2] + "AA", parts[2]])
    with pytest.raises(InvalidTokenError):
        decode_token(tampered)


@pytest.mark.fast
def test_wrong_secret_rejected() -> None:
    """Token signed with a different key must not verify under our settings."""
    settings = get_settings()
    foreign = jwt.encode(
        {"sub": "1", "exp": 9999999999},
        "different-secret",
        algorithm=settings.jwt_algorithm,
    )
    with pytest.raises(InvalidTokenError):
        decode_token(foreign)


@pytest.mark.fast
def test_token_missing_sub_rejected() -> None:
    settings = get_settings()
    bogus = jwt.encode({"exp": 9999999999}, settings.jwt_secret, algorithm=settings.jwt_algorithm)
    with pytest.raises(InvalidTokenError):
        decode_token(bogus)
