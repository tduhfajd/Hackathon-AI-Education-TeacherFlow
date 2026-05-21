"""add tasks.original_text_html and variants.content_html

Revision ID: b7e8f9a0c1d2
Revises: a1b2c3d4e5f6
Create Date: 2026-05-21 14:00:00.000000

Phase 2 UX: persist TipTap HTML for reference and teacher-edited variants.
Nullable — LLM-generated variants stay plain-text until the teacher edits.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "b7e8f9a0c1d2"
down_revision: Union[str, Sequence[str], None] = "a1b2c3d4e5f6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "tasks",
        sa.Column("original_text_html", sa.Text(), nullable=True),
    )
    op.add_column(
        "variants",
        sa.Column("content_html", sa.Text(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("variants", "content_html")
    op.drop_column("tasks", "original_text_html")
