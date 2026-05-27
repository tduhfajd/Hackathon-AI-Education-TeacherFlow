"""Add task_edited to modification_events check constraint."""

from __future__ import annotations

from alembic import op

revision = "d0e1f2a3b4c5"
down_revision = "c9d0e1f2a3b4"
branch_labels = None
depends_on = None

_EVENT_TYPES = (
    "generation_completed",
    "task_edited",
    "variant_edited",
    "variant_regenerated",
    "variant_deleted",
    "export_pdf",
    "export_docx",
    "export_zip",
)
_CHECK = "event_type IN (" + ", ".join(f"'{t}'" for t in _EVENT_TYPES) + ")"


def upgrade() -> None:
    op.drop_constraint(
        op.f("ck_modification_events_event_type_enum"),
        "modification_events",
        type_="check",
    )
    op.create_check_constraint(
        op.f("ck_modification_events_event_type_enum"),
        "modification_events",
        _CHECK,
    )


def downgrade() -> None:
    op.drop_constraint(
        op.f("ck_modification_events_event_type_enum"),
        "modification_events",
        type_="check",
    )
    op.create_check_constraint(
        op.f("ck_modification_events_event_type_enum"),
        "modification_events",
        "event_type IN ("
        "'generation_completed', 'variant_edited', 'variant_regenerated', "
        "'variant_deleted', 'export_pdf', 'export_docx', 'export_zip'"
        ")",
    )
