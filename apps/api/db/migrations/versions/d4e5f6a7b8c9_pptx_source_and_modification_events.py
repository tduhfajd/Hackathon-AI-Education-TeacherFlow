"""pptx source_type + modification_events audit table

Revision ID: d4e5f6a7b8c9
Revises: c3d4e5f6a7b8
Create Date: 2026-05-22 18:00:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "d4e5f6a7b8c9"
down_revision: Union[str, Sequence[str], None] = "c3d4e5f6a7b8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_JSONB = postgresql.JSONB(astext_type=sa.Text()).with_variant(sa.JSON(), "sqlite")


def upgrade() -> None:
    op.drop_constraint(
        op.f("ck_tasks_source_type_enum"), "tasks", type_="check"
    )
    op.create_check_constraint(
        op.f("ck_tasks_source_type_enum"),
        "tasks",
        "source_type IN ('text', 'pdf', 'docx', 'pptx', 'img')",
    )

    op.create_table(
        "modification_events",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("task_id", sa.BigInteger(), nullable=True),
        sa.Column("variant_set_id", sa.BigInteger(), nullable=True),
        sa.Column("variant_id", sa.BigInteger(), nullable=True),
        sa.Column("event_type", sa.String(length=40), nullable=False),
        sa.Column("detail_json", _JSONB, nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "event_type IN ("
            "'generation_completed', 'variant_edited', 'variant_regenerated', "
            "'export_pdf', 'export_docx', 'export_zip'"
            ")",
            name=op.f("ck_modification_events_event_type_enum"),
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["task_id"], ["tasks.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["variant_set_id"], ["variant_sets.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(["variant_id"], ["variants.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_modification_events_task_id_created_at"),
        "modification_events",
        ["task_id", "created_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_modification_events_task_id_created_at"),
        table_name="modification_events",
    )
    op.drop_table("modification_events")
    op.drop_constraint(
        op.f("ck_tasks_source_type_enum"), "tasks", type_="check"
    )
    op.create_check_constraint(
        op.f("ck_tasks_source_type_enum"),
        "tasks",
        "source_type IN ('text', 'pdf', 'docx', 'img')",
    )
