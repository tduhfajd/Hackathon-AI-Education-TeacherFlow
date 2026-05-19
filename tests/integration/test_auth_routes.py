"""Integration tests for auth routes — signup, login, me.

Uses aiosqlite in-memory: avoids the Day 1 dependency on a live Postgres
for unit tests, while still exercising the full request → SQLAlchemy →
response path. JSONB/ARRAY columns from other tables aren't touched —
we create only `users` here.

Tagged neither `fast` nor `smoke`: lives in the default suite. Runs in
~300ms which is the cost of bcrypt twice (signup + login) — that's
inherent to bcrypt, not test overhead.
"""

from __future__ import annotations

from collections.abc import AsyncIterator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from apps.api.db.models import User
from apps.api.db.session import get_session
from apps.api.main import create_app


@pytest.fixture
async def client() -> AsyncIterator[AsyncClient]:
    """Spin up the app with an in-memory SQLite for the User table only.

    Each test gets a fresh engine so users don't leak across tests.

    User.id uses BigInteger.with_variant(Integer, 'sqlite') in the model
    so SQLite gets autoincrement for free.
    """
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", future=True)

    async with engine.begin() as conn:
        # Only the users table — JSONB/ARRAY columns elsewhere don't translate
        # to SQLite. Auth doesn't touch them.
        await conn.run_sync(User.__table__.create)

    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    async def override_get_session():
        async with session_factory() as session:
            yield session

    app = create_app()
    app.dependency_overrides[get_session] = override_get_session

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    await engine.dispose()


# --- signup ---------------------------------------------------------------

async def test_signup_creates_user_and_returns_token(client: AsyncClient) -> None:
    r = await client.post(
        "/auth/signup",
        json={"email": "teacher@example.com", "password": "longenough123"},
    )
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["token_type"] == "bearer"
    assert isinstance(body["access_token"], str) and len(body["access_token"]) > 20
    assert body["user"]["email"] == "teacher@example.com"
    assert isinstance(body["user"]["id"], int)


async def test_signup_duplicate_email_409(client: AsyncClient) -> None:
    payload = {"email": "dup@example.com", "password": "longenough123"}
    r1 = await client.post("/auth/signup", json=payload)
    assert r1.status_code == 201

    r2 = await client.post("/auth/signup", json=payload)
    assert r2.status_code == 409
    assert "already registered" in r2.json()["detail"]


async def test_signup_short_password_422(client: AsyncClient) -> None:
    r = await client.post(
        "/auth/signup",
        json={"email": "x@example.com", "password": "short"},
    )
    assert r.status_code == 422


async def test_signup_invalid_email_422(client: AsyncClient) -> None:
    r = await client.post(
        "/auth/signup",
        json={"email": "not-an-email", "password": "longenough123"},
    )
    assert r.status_code == 422


# --- login ----------------------------------------------------------------

async def test_login_with_correct_credentials(client: AsyncClient) -> None:
    await client.post(
        "/auth/signup",
        json={"email": "u@example.com", "password": "longenough123"},
    )
    r = await client.post(
        "/auth/login",
        json={"email": "u@example.com", "password": "longenough123"},
    )
    assert r.status_code == 200
    assert "access_token" in r.json()


async def test_login_wrong_password_401(client: AsyncClient) -> None:
    await client.post(
        "/auth/signup",
        json={"email": "u@example.com", "password": "longenough123"},
    )
    r = await client.post(
        "/auth/login",
        json={"email": "u@example.com", "password": "wrongpassword1"},
    )
    assert r.status_code == 401
    # Same generic message — must not leak whether the email exists.
    assert "invalid email or password" in r.json()["detail"]


async def test_login_unknown_email_401(client: AsyncClient) -> None:
    """Must return the same 401 as wrong-password to avoid user enumeration."""
    r = await client.post(
        "/auth/login",
        json={"email": "ghost@example.com", "password": "anypassword12"},
    )
    assert r.status_code == 401
    assert "invalid email or password" in r.json()["detail"]


# --- me -------------------------------------------------------------------

async def test_me_returns_current_user(client: AsyncClient) -> None:
    sr = await client.post(
        "/auth/signup",
        json={"email": "me@example.com", "password": "longenough123"},
    )
    token = sr.json()["access_token"]

    r = await client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert r.json()["email"] == "me@example.com"


async def test_me_without_token_401(client: AsyncClient) -> None:
    r = await client.get("/auth/me")
    assert r.status_code == 401


async def test_me_with_invalid_token_401(client: AsyncClient) -> None:
    r = await client.get(
        "/auth/me", headers={"Authorization": "Bearer this.is.not.a.jwt"}
    )
    assert r.status_code == 401
