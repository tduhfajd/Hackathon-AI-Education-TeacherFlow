"""FastAPI dependency — extract current user from Authorization header.

Used by every protected route (tasks, variants, exports, library, jobs).
The dependency is intentionally async even though the JWT decode is sync,
so callers can `Depends(get_current_user)` without thinking about it and
we can hook DB lookups in later without changing the signature.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from apps.api.auth.jwt import InvalidTokenError, decode_token
from apps.api.db.models import User
from apps.api.db.session import get_session

_bearer = HTTPBearer(auto_error=False)


async def get_current_user(
    creds: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> User:
    """Resolve the user that owns the Bearer token, or raise 401.

    We return the actual User row (not just the id) so handlers don't all
    have to re-fetch it; cost is one extra `select` per request, fine for
    MVP traffic levels.
    """
    if creds is None or creds.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="missing bearer token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        user_id = decode_token(creds.credentials)
    except InvalidTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"invalid token: {exc}",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    user = await session.get(User, user_id)
    if user is None:
        # Token signed for a deleted user — treat as auth failure, not 404.
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="user no longer exists",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user
