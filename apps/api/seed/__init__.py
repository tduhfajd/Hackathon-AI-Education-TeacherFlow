"""Seed package — idempotent reference-data population.

Invoked by docker-entrypoint.sh after `alembic upgrade head` and before
`uvicorn`. Each module here is a standalone script that can be run via
`python -m apps.api.seed.<module>` and must exit 0 on success, nonzero
on failure (which aborts container startup).

Day 1 modules:
  - policies.py: validates apps/api/policies/*.yaml frontmatter (Day 3+)
"""
