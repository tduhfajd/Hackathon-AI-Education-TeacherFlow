"""Catalog grade visibility — mirrors phase 6 UI acceptance criteria."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

pytestmark = pytest.mark.fast

REPO = Path(__file__).resolve().parents[2]
CATALOG_PATH = REPO / "apps" / "api" / "subjects" / "catalog.yaml"


def _load_catalog() -> list[dict]:
    data = yaml.safe_load(CATALOG_PATH.read_text(encoding="utf-8"))
    return data["subjects"]


def _available_for_grade(entry: dict, grade: int) -> bool:
    if grade in entry.get("grades", []):
        return True
    return any(grade in c.get("grades", []) for c in entry.get("courses", []))


def _slugs_for_grade(grade: int) -> set[str]:
    return {
        s["slug"]
        for s in _load_catalog()
        if _available_for_grade(s, grade)
    }


def test_grade_6_has_biology_geography_not_physics_chemistry() -> None:
    slugs = _slugs_for_grade(6)
    assert "biology" in slugs
    assert "geography" in slugs
    assert "physics" not in slugs
    assert "chemistry" not in slugs


def test_grade_8_has_physics_chemistry_obzh() -> None:
    slugs = _slugs_for_grade(8)
    assert "physics" in slugs
    assert "chemistry" in slugs
    assert "obzr" in slugs


def test_grade_4_has_world_around() -> None:
    slugs = _slugs_for_grade(4)
    assert "world_around" in slugs


def test_grade_10_has_individual_project() -> None:
    slugs = _slugs_for_grade(10)
    assert "individual_project" in slugs
