"""Database package — SQLAlchemy 2.0 models, session factory, Alembic env.

Layout (matches plan §1.4 / `apps/api/db/`):

  models.py       — Declarative `Base` + every table from plan §1.3
  session.py      — Async + sync engine/session factories
  migrations/     — Alembic project (env.py, versions/)

Plan §1.3 schema is the source of truth for column names and types. Any
divergence here will surface as a goldset/migration failure, so don't
add columns ad-hoc — add them in the plan first.

Do NOT import models from this `__init__` — keeps the package cheap to
import in code paths that don't need DB (e.g. `apps.api.config`,
`apps.api.llm.*`). Pull models explicitly from `apps.api.db.models`.
"""
