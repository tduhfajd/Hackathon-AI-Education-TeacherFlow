"""JWT issue + verify.

We use HS256 with a shared secret from settings — asymmetric keys would be
overkill for a single-instance API. Tokens carry `sub` (user id as string,
per RFC 7519 §4.1.2) and `exp`; nothing else. No refresh tokens, no scopes,
no revocation list — keep MVP simple.

If a token has expired or fails signature verification, `decode_token` raises
`InvalidTokenError`. Callers should let that surface as 401, not 500.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import jwt
from jwt.exceptions import InvalidTokenError

from apps.api.config import get_settings

__all__ = ["create_access_token", "decode_token", "InvalidTokenError"]


def create_access_token(user_id: int, expires_delta: timedelta | None = None) -> str:
    """Issue a signed JWT for `user_id` valid for `expires_delta` (default: settings)."""
    settings = get_settings()
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=settings.jwt_access_token_expire_minutes)
    )
    payload = {"sub": str(user_id), "exp": expire}
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_token(token: str) -> int:
    """Verify signature + expiry; return user_id. Raises InvalidTokenError on failure."""
    settings = get_settings()
    payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    sub = payload.get("sub")
    if sub is None:
        raise InvalidTokenError("missing sub claim")
    try:
        return int(sub)
    except (TypeError, ValueError) as exc:
        raise InvalidTokenError("sub is not an integer user_id") from exc
