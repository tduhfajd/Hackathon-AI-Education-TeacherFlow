"""add variant_sets.analyzed_profile_json

Revision ID: a1b2c3d4e5f6
Revises: 88d7744660d7
Create Date: 2026-05-19 21:30:00.000000

Day 4 PR #18. Caches the AnalyzerOutput dict produced during pipeline
execution so GET /variant_sets/{id} can return the full difficulty profile
without re-running the analyzer.

Nullable: existing rows (none in prod yet, but defensive) and any
variant_set whose pipeline crashed before the analyzer finished keep NULL.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = 'a1b2c3d4e5f6'
down_revision: Union[str, Sequence[str], None] = '88d7744660d7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'variant_sets',
        sa.Column(
            'analyzed_profile_json',
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=True,
        ),
    )


def downgrade() -> None:
    op.drop_column('variant_sets', 'analyzed_profile_json')
