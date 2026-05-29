"""methodical_materials table + variant_sets.methodical_advice_json

Revision ID: e1f2a3b4c5d6
Revises: d0e1f2a3b4c5
Create Date: 2026-05-29 12:10:00.000000

Methodical materials feature (advisory compliance). Per-user reference
documents (методичка, КТП, критерии, ...) used by the decoupled
POST /variant_sets/{id}/methodical-check endpoint. The advice column on
variant_sets is nullable and never touched by the generation hot path.

CHECK constraint literals are frozen here on purpose — migrations are
snapshots and must not import app constants that may drift later.
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "e1f2a3b4c5d6"
down_revision: Union[str, Sequence[str], None] = "d0e1f2a3b4c5"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "methodical_materials",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("title", sa.String(length=500), nullable=False),
        sa.Column("material_type", sa.String(length=30), nullable=False),
        sa.Column("scope", sa.String(length=20), nullable=False),
        sa.Column("subject", sa.String(length=50), nullable=True),
        sa.Column("grade_level", sa.Integer(), nullable=True),
        sa.Column("course_slug", sa.String(length=50), nullable=True),
        sa.Column("topic_tag", sa.String(length=200), nullable=True),
        sa.Column("source_type", sa.String(length=20), nullable=False),
        sa.Column("blob_ref", sa.String(length=500), nullable=True),
        sa.Column("extracted_text", sa.Text(), nullable=False),
        sa.Column("char_count", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "material_type IN ('methodichka', 'rabochaya_programma', 'ktp', "
            "'criteria', 'demoversiya', 'trebovaniya', 'custom')",
            name=op.f("ck_methodical_materials_material_type_enum"),
        ),
        sa.CheckConstraint(
            "scope IN ('general', 'subject')",
            name=op.f("ck_methodical_materials_material_scope_enum"),
        ),
        sa.CheckConstraint(
            "source_type IN ('docx', 'txt')",
            name=op.f("ck_methodical_materials_material_source_type_enum"),
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_methodical_materials_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_methodical_materials")),
    )
    op.create_index(
        op.f("ix_methodical_materials_user_id_created_at"),
        "methodical_materials",
        ["user_id", "created_at"],
        unique=False,
    )

    op.add_column(
        "variant_sets",
        sa.Column(
            "methodical_advice_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=True,
        ),
    )


def downgrade() -> None:
    op.drop_column("variant_sets", "methodical_advice_json")
    op.drop_index(
        op.f("ix_methodical_materials_user_id_created_at"),
        table_name="methodical_materials",
    )
    op.drop_table("methodical_materials")
