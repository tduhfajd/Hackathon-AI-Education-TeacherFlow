"""tasks: grade_level, course_slug, subject_catalog_version

Revision ID: b8c9d0e1f2a3
Revises: a7b8c9d0e1f2
Create Date: 2026-05-25 12:00:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "b8c9d0e1f2a3"
down_revision: Union[str, Sequence[str], None] = "a7b8c9d0e1f2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("tasks", sa.Column("grade_level", sa.Integer(), nullable=True))
    op.add_column(
        "tasks",
        sa.Column("course_slug", sa.String(length=50), nullable=True),
    )
    op.add_column(
        "tasks",
        sa.Column("subject_catalog_version", sa.String(length=20), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("tasks", "subject_catalog_version")
    op.drop_column("tasks", "course_slug")
    op.drop_column("tasks", "grade_level")
