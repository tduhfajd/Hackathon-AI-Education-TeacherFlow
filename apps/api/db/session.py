"""Engine + session factories for the FastAPI app.

Two engines because we have two URLs (see .env.example):

  DATABASE_URL          postgresql+asyncpg://...  — async, hot path
  ALEMBIC_DATABASE_URL  postgresql://...          — sync, Alembic + scripts

The async engine is used by route handlers via `get_session()` (FastAPI
dependency). The sync engine is what Alembic's env.py runs against,
which keeps migrations driver-agnostic (asyncpg can't run DDL with
implicit transactions in the way Alembic expects).

Both factories are lazy singletons — constructed on first use so
`pytest -m fast` doesn't open a connection just by importing.
"""

from __future__ import annotations

from functools import lru_cache
from typing import AsyncIterator

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import Session, sessionmaker

from apps.api.config import get_settings


@lru_cache(maxsize=1)
def get_async_engine() -> AsyncEngine:
    settings = get_settings()
    return create_async_engine(settings.database_url, pool_pre_ping=True)


@lru_cache(maxsize=1)
def get_sync_engine() -> Engine:
    settings = get_settings()
    return create_engine(settings.alembic_database_url, pool_pre_ping=True)


@lru_cache(maxsize=1)
def _async_session_factory() -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(get_async_engine(), expire_on_commit=False)


@lru_cache(maxsize=1)
def _sync_session_factory() -> sessionmaker[Session]:
    return sessionmaker(get_sync_engine(), expire_on_commit=False)


async def get_session() -> AsyncIterator[AsyncSession]:
    """FastAPI dependency — yields an async session, closes on response."""
    async with _async_session_factory()() as session:
        yield session


def get_sync_session() -> Session:
    """For scripts and migrations only — caller is responsible for `close()`."""
    return _sync_session_factory()()
