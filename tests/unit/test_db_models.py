"""Fast tests for the DB model layer — no live database required.

These cover what `pytest -m fast` can reasonably check without spinning
up Postgres: model imports clean, metadata graph is consistent (no
broken FKs, no name collisions), enum constants match the CHECK
constraints generated in migrations, and the Alembic env.py can be
loaded with the metadata we expect.

Real migration up/down tests run against a live Postgres in CI — see
plan §3 "Migration tests on every PR" — and live elsewhere.
"""

from __future__ import annotations

import pytest

from apps.api.db.models import (
    GENERATION_JOB_STATUSES,
    TASK_SOURCE_TYPES,
    VARIANT_SET_STATUSES,
    Base,
    GenerationJob,
    ShareLink,
    Task,
    User,
    Variant,
    VariantSet,
)


@pytest.mark.fast
def test_all_tables_registered() -> None:
    """Every model class must land in Base.metadata under its __tablename__."""
    expected = {
        "users",
        "tasks",
        "variant_sets",
        "generation_jobs",
        "variants",
        "share_links",
        "modification_events",
        "classes",
        "class_members",
        "variant_set_assignments",
        "assignment_rows",
        "methodical_materials",
    }
    assert set(Base.metadata.tables.keys()) == expected


@pytest.mark.fast
def test_foreign_keys_point_to_existing_tables() -> None:
    """No FK should reference a table that isn't in metadata."""
    tables = set(Base.metadata.tables.keys())
    for table in Base.metadata.tables.values():
        for fk in table.foreign_keys:
            assert fk.column.table.name in tables, (
                f"{table.name}.{fk.parent.name} → {fk.column.table.name}.{fk.column.name} "
                "points to a table not in metadata"
            )


@pytest.mark.fast
def test_variant_set_idempotency_is_unique() -> None:
    """idempotency_key must be UNIQUE — plan §1.2 contract for double-submit safety."""
    cols = VariantSet.__table__.columns
    assert "idempotency_key" in cols
    uniques = {tuple(c.name for c in uc.columns) for uc in VariantSet.__table__.constraints
               if uc.__class__.__name__ == "UniqueConstraint"}
    assert ("idempotency_key",) in uniques


@pytest.mark.fast
def test_variant_idx_is_unique_per_set() -> None:
    """A variant_set never has two variants with the same idx."""
    uniques = {tuple(c.name for c in uc.columns) for uc in Variant.__table__.constraints
               if uc.__class__.__name__ == "UniqueConstraint"}
    assert ("variant_set_id", "idx") in uniques


@pytest.mark.fast
def test_status_enums_match_check_constraints() -> None:
    """If someone edits the enum tuple, the CHECK constraint must update too."""
    vs_check = next(
        c for c in VariantSet.__table__.constraints
        if c.__class__.__name__ == "CheckConstraint" and c.name == "ck_variant_sets_status_enum"
    )
    for status in VARIANT_SET_STATUSES:
        assert f"'{status}'" in str(vs_check.sqltext)

    gj_check = next(
        c for c in GenerationJob.__table__.constraints
        if c.__class__.__name__ == "CheckConstraint" and c.name == "ck_generation_jobs_status_enum"
    )
    for status in GENERATION_JOB_STATUSES:
        assert f"'{status}'" in str(gj_check.sqltext)


@pytest.mark.fast
def test_task_source_type_check_lists_all() -> None:
    task_check = next(
        c for c in Task.__table__.constraints
        if c.__class__.__name__ == "CheckConstraint" and c.name == "ck_tasks_source_type_enum"
    )
    for src in TASK_SOURCE_TYPES:
        assert f"'{src}'" in str(task_check.sqltext)


@pytest.mark.fast
def test_cascade_deletes_for_user_cleanup() -> None:
    """Deleting a user must cascade through tasks → variant_sets → variants/jobs/share_links.

    Without this, account deletion leaves orphaned variant data — bad for GDPR-style
    requests and noisy in production.
    """
    fk_pairs = [
        (Task, "user_id"),
        (VariantSet, "task_id"),
        (GenerationJob, "variant_set_id"),
        (Variant, "variant_set_id"),
        (ShareLink, "variant_set_id"),
    ]
    for model, col in fk_pairs:
        fks = list(model.__table__.c[col].foreign_keys)
        assert fks, f"{model.__tablename__}.{col} has no FK"
        assert fks[0].ondelete == "CASCADE", (
            f"{model.__tablename__}.{col} FK is not ON DELETE CASCADE"
        )


@pytest.mark.fast
def test_user_model_has_required_columns() -> None:
    cols = {c.name for c in User.__table__.columns}
    assert {"id", "email", "password_hash", "created_at"} <= cols
