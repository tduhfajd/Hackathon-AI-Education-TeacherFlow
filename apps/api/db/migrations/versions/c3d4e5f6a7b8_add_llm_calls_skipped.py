"""add generation_jobs.llm_calls_skipped

Revision ID: c3d4e5f6a7b8
Revises: b7e8f9a0c1d2
Create Date: 2026-05-22 12:00:00.000000

Plan P1-D: persist deterministic judge skips for demo / debugging.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c3d4e5f6a7b8"
down_revision: Union[str, Sequence[str], None] = "b7e8f9a0c1d2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "generation_jobs",
        sa.Column("llm_calls_skipped", sa.Integer(), server_default="0", nullable=False),
    )


def downgrade() -> None:
    op.drop_column("generation_jobs", "llm_calls_skipped")
