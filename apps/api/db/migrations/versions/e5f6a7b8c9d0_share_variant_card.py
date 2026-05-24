"""share_links: per-variant card shares without answers

Revision ID: e5f6a7b8c9d0
Revises: d4e5f6a7b8c9
Create Date: 2026-05-22 20:00:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "e5f6a7b8c9d0"
down_revision: Union[str, Sequence[str], None] = "d4e5f6a7b8c9"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "share_links",
        sa.Column(
            "share_kind",
            sa.String(length=32),
            nullable=False,
            server_default="variant_set_legacy",
        ),
    )
    op.add_column(
        "share_links",
        sa.Column("variant_id", sa.BigInteger(), nullable=True),
    )
    op.add_column(
        "share_links",
        sa.Column("assignment_row_id", sa.BigInteger(), nullable=True),
    )
    op.add_column(
        "share_links",
        sa.Column(
            "include_answers",
            sa.Boolean(),
            nullable=False,
            server_default="false",
        ),
    )
    op.create_foreign_key(
        op.f("fk_share_links_variant_id_variants"),
        "share_links",
        "variants",
        ["variant_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_check_constraint(
        op.f("ck_share_links_share_kind_enum"),
        "share_links",
        "share_kind IN ('variant_card', 'variant_set_legacy')",
    )
    op.create_check_constraint(
        op.f("ck_share_links_variant_card_has_variant"),
        "share_links",
        "(share_kind != 'variant_card') OR (variant_id IS NOT NULL)",
    )
    op.create_check_constraint(
        op.f("ck_share_links_variant_card_no_answers"),
        "share_links",
        "(share_kind != 'variant_card') OR (include_answers = false)",
    )


def downgrade() -> None:
    op.drop_constraint(
        op.f("ck_share_links_variant_card_no_answers"),
        "share_links",
        type_="check",
    )
    op.drop_constraint(
        op.f("ck_share_links_variant_card_has_variant"),
        "share_links",
        type_="check",
    )
    op.drop_constraint(
        op.f("ck_share_links_share_kind_enum"),
        "share_links",
        type_="check",
    )
    op.drop_constraint(
        op.f("fk_share_links_variant_id_variants"),
        "share_links",
        type_="foreignkey",
    )
    op.drop_column("share_links", "include_answers")
    op.drop_column("share_links", "assignment_row_id")
    op.drop_column("share_links", "variant_id")
    op.drop_column("share_links", "share_kind")
