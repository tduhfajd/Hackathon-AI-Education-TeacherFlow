"""Alembic environment — reads ALEMBIC_DATABASE_URL from Settings.

URL precedence:
  1. `-x url=...` CLI override (handy for one-off migrations against
     non-default DBs, e.g. `alembic -x url=postgresql://... upgrade head`)
  2. `ALEMBIC_DATABASE_URL` env (loaded by pydantic-settings from .env)
  3. `sqlalchemy.url` in alembic.ini (we leave it blank — fail loudly)

`target_metadata` points at our Declarative `Base` so
`alembic revision --autogenerate` sees every model.
"""

from __future__ import annotations

import sys
from logging.config import fileConfig
from pathlib import Path

from sqlalchemy import engine_from_config, pool

from alembic import context

# Make `apps.api.*` importable when Alembic is invoked from the repo root
# (the usual case via `make migrate`) or from anywhere else.
REPO_ROOT = Path(__file__).resolve().parents[4]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from apps.api.config import get_settings  # noqa: E402
from apps.api.db.models import Base  # noqa: E402

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def _resolve_url() -> str:
    x_args = context.get_x_argument(as_dictionary=True)
    if x_args.get("url"):
        return x_args["url"]
    return get_settings().alembic_database_url


def run_migrations_offline() -> None:
    url = _resolve_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
        compare_server_default=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    section = config.get_section(config.config_ini_section, {})
    section["sqlalchemy.url"] = _resolve_url()
    connectable = engine_from_config(
        section,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
            compare_server_default=True,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
