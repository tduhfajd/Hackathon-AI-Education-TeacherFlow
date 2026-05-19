"""Password hashing with bcrypt.

bcrypt is intentionally slow (~100ms per hash) — that's the security feature.
Tests that hash passwords will be slower than pure-logic tests, which is why
we split auth primitives (fast) from auth routes (integration).
"""

from __future__ import annotations

import bcrypt


def hash_password(plain: str) -> str:
    """Hash a plaintext password. Returns a bcrypt hash string."""
    return bcrypt.hashpw(plain.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    """Verify a plaintext password against a bcrypt hash.

    Returns False (not raise) on malformed hash — a corrupt DB row shouldn't
    500 the login route.
    """
    try:
        return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))
    except (ValueError, TypeError):
        return False
