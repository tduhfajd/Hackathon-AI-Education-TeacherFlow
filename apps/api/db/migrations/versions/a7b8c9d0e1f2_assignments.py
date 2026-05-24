"""variant_set_assignments and assignment_rows

Revision ID: a7b8c9d0e1f2
Revises: f6a7b8c9d0e1
Create Date: 2026-05-24 14:00:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "a7b8c9d0e1f2"
down_revision: Union[str, Sequence[str], None] = "f6a7b8c9d0e1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "variant_set_assignments",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("variant_set_id", sa.BigInteger(), nullable=False),
        sa.Column("class_id", sa.BigInteger(), nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("algorithm", sa.String(length=32), nullable=False),
        sa.Column("seed", sa.String(length=64), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["variant_set_id"],
            ["variant_sets.id"],
            name=op.f("fk_variant_set_assignments_variant_set_id_variant_sets"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["class_id"],
            ["classes.id"],
            name=op.f("fk_variant_set_assignments_class_id_classes"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_variant_set_assignments_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_variant_set_assignments")),
    )
    op.create_index(
        op.f("ix_variant_set_assignments_variant_set_id_created_at"),
        "variant_set_assignments",
        ["variant_set_id", "created_at"],
        unique=False,
    )

    op.create_table(
        "assignment_rows",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("assignment_id", sa.BigInteger(), nullable=False),
        sa.Column("member_id", sa.BigInteger(), nullable=False),
        sa.Column("variant_id", sa.BigInteger(), nullable=False),
        sa.Column("variant_index", sa.Integer(), nullable=False),
        sa.Column("on_site", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("remote", sa.Boolean(), nullable=False, server_default="false"),
        sa.ForeignKeyConstraint(
            ["assignment_id"],
            ["variant_set_assignments.id"],
            name=op.f("fk_assignment_rows_assignment_id_variant_set_assignments"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["member_id"],
            ["class_members.id"],
            name=op.f("fk_assignment_rows_member_id_class_members"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["variant_id"],
            ["variants.id"],
            name=op.f("fk_assignment_rows_variant_id_variants"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_assignment_rows")),
        sa.UniqueConstraint(
            "assignment_id",
            "member_id",
            name=op.f("uq_assignment_rows_assignment_id_member_id"),
        ),
    )
    op.create_index(
        op.f("ix_assignment_rows_assignment_id"),
        "assignment_rows",
        ["assignment_id"],
        unique=False,
    )

    op.create_foreign_key(
        op.f("fk_share_links_assignment_row_id_assignment_rows"),
        "share_links",
        "assignment_rows",
        ["assignment_row_id"],
        ["id"],
        ondelete="SET NULL",
    )


def downgrade() -> None:
    op.drop_constraint(
        op.f("fk_share_links_assignment_row_id_assignment_rows"),
        "share_links",
        type_="foreignkey",
    )
    op.drop_index(op.f("ix_assignment_rows_assignment_id"), table_name="assignment_rows")
    op.drop_table("assignment_rows")
    op.drop_index(
        op.f("ix_variant_set_assignments_variant_set_id_created_at"),
        table_name="variant_set_assignments",
    )
    op.drop_table("variant_set_assignments")
