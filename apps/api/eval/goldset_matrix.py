"""Goldset discovery, tier filtering, and blocking vs report-only policy."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import yaml

from apps.api.subjects.loader import load_catalog

GoldsetTier = Literal["smoke", "coverage", "strict", "all"]

REPO_ROOT = Path(__file__).resolve().parents[3]
GOLDSET_DIR = REPO_ROOT / "docs" / "goldset"
MATRIX_PATH = GOLDSET_DIR / "matrix.yaml"

_LEGACY_BLOCKING = frozenset({"math", "english"})


@dataclass(frozen=True)
class GoldsetEntry:
    fixture_id: str
    path: Path
    subject_dir: str
    yaml_subject: str
    method_family: str
    entry_id: str

    @property
    def blocking(self) -> bool:
        return self.subject_dir in blocking_subject_dirs()


@dataclass
class GoldsetMatrixConfig:
    version: str
    blocking_subject_dirs: frozenset[str]
    smoke_representatives: dict[str, str]

    @classmethod
    def load(cls, path: Path = MATRIX_PATH) -> GoldsetMatrixConfig:
        if not path.is_file():
            return cls(
                version="0",
                blocking_subject_dirs=_LEGACY_BLOCKING,
                smoke_representatives={},
            )
        raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        dirs = raw.get("blocking_subject_dirs") or list(_LEGACY_BLOCKING)
        reps_raw = raw.get("smoke_representatives") or {}
        reps = {str(k): str(v) for k, v in reps_raw.items()} if isinstance(reps_raw, dict) else {}
        return cls(
            version=str(raw.get("version", "1.0")),
            blocking_subject_dirs=frozenset(str(d) for d in dirs),
            smoke_representatives=reps,
        )


def blocking_subject_dirs() -> frozenset[str]:
    return GoldsetMatrixConfig.load().blocking_subject_dirs


def _method_family_for_subject(slug: str) -> str:
    catalog = load_catalog()
    needle = slug.strip().lower()
    for entry in catalog.subjects:
        if entry.slug == needle:
            return entry.method_family
        for alias in entry.legacy_aliases or []:
            if alias.lower() == needle:
                return entry.method_family
    if needle == "math":
        return "math"
    if needle == "english":
        return "language_foreign"
    return "generic"


def collect_goldset_entries(
    goldset_dir: Path = GOLDSET_DIR,
) -> list[GoldsetEntry]:
    """Walk docs/goldset/<subject-dir>/*.yaml (all subject directories)."""
    if not goldset_dir.is_dir():
        return []
    entries: list[GoldsetEntry] = []
    for subject_dir in sorted(goldset_dir.iterdir()):
        if not subject_dir.is_dir():
            continue
        if subject_dir.name.startswith("."):
            continue
        for path in sorted(subject_dir.glob("*.yaml")):
            data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
            full_id = str(data["id"])
            fixture_id = full_id.split("-", 1)[0]
            yaml_subject = str(data.get("subject", subject_dir.name)).strip().lower()
            entries.append(
                GoldsetEntry(
                    fixture_id=fixture_id,
                    path=path,
                    subject_dir=subject_dir.name,
                    yaml_subject=yaml_subject,
                    method_family=_method_family_for_subject(yaml_subject),
                    entry_id=full_id,
                )
            )
    return entries


def resolve_tier(
    tier: str | None = None,
    *,
    env: dict[str, str] | None = None,
) -> GoldsetTier:
    source = os.environ if env is None else env
    raw = (tier or source.get("GOLDSET_TIER", "coverage")).strip().lower()
    if raw in {"smoke", "coverage", "strict", "all"}:
        return raw  # type: ignore[return-value]
    return "coverage"


def filter_entries_by_tier(
    entries: list[GoldsetEntry],
    tier: GoldsetTier,
) -> list[GoldsetEntry]:
    if tier in {"all", "strict"}:
        return list(entries)
    if tier == "coverage":
        blocking = blocking_subject_dirs()
        return [e for e in entries if e.subject_dir in blocking]
    # smoke: one entry per method_family (stable: sort by entry_id, optional pin)
    matrix = GoldsetMatrixConfig.load()
    by_id = {e.entry_id: e for e in entries}
    by_family: dict[str, GoldsetEntry] = {}
    for entry in sorted(entries, key=lambda e: (e.method_family, e.entry_id)):
        if entry.method_family not in by_family:
            by_family[entry.method_family] = entry
    for family, entry_id in matrix.smoke_representatives.items():
        pinned = by_id.get(entry_id)
        if pinned is not None and pinned.method_family == family:
            by_family[family] = pinned
    return list(by_family.values())


def should_block_on_failure(entry: GoldsetEntry) -> bool:
    """Blocking subjects fail CI; others are report-only unless forced."""
    if os.environ.get("GOLDSET_BLOCK_ALL_SUBJECTS") == "1":
        return True
    try:
        from apps.api.subjects.rollout import subjects_report_only_goldset

        if subjects_report_only_goldset():
            return entry.blocking
    except Exception:  # noqa: BLE001 — settings optional in bare pytest imports
        pass
    if os.environ.get("SUBJECTS_REPORT_ONLY_GOLDSET", "1") == "0":
        return True
    return entry.blocking
