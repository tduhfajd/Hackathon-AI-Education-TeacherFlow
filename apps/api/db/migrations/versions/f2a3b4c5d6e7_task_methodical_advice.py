"""tasks.methodical_advice_json

Revision ID: f2a3b4c5d6e7
Revises: e1f2a3b4c5d6
Create Date: 2026-05-29 13:00:00.000000

Reference-task methodical check (advisory). Stores the advice for the эталон
itself, produced by the decoupled POST /tasks/{id}/methodical-check endpoint.
Distinct from variant_sets.methodical_advice_json (which checks a generated
set). Nullable; never touched by the generation hot path.
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "f2a3b4c5d6e7"
down_revision: Union[str, Sequence[str], None] = "e1f2a3b4c5d6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "tasks",
        sa.Column(
            "methodical_advice_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=True,
        ),
    )


def downgrade() -> None:
    op.drop_column("tasks", "methodical_advice_json")
