"""Load and resolve versioned difficulty policies from YAML on disk.

Policies live under ``apps/api/policies/`` (root, ``families/``, optional ``subjects/``).
``variant_sets.policy_name`` + ``policy_version`` record which policy ran.

Selection order (plan §6 / phase 5):

  1. ``subjects/{slug}__{course}.yaml`` when course_slug is set
  2. ``subjects/{slug}.yaml`` when present
  3. legacy demo ``math`` / ``english`` at repo root
  4. ``families/{method_family}.yaml`` from catalog or profile
  5. ``_base.yaml``
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field

from apps.api.subjects.loader import get_subject, resolve_subject_slug

POLICIES_DIR = Path(__file__).resolve().parent

_ROOT_STEMS = ("_base", "math", "english")
_DEFAULT_STRICT_AXES = frozenset({
    "bloom_level",
    "answer_form",
    "numeric_range_class",
    "solution_uniqueness",
    "cefr_level",
})


class PolicyDocument(BaseModel):
    """Parsed policy YAML after optional ``extends`` merge."""

    policy_name: str = Field(min_length=1, max_length=50)
    policy_version: str = Field(min_length=1, max_length=20)
    description: str = ""
    extends: str | None = None
    strict_axes: list[str] = Field(default_factory=list)
    thresholds: dict[str, Any] = Field(default_factory=dict)
    verdict_rules: dict[str, str] = Field(default_factory=dict)
    repair_policy: dict[str, Any] = Field(default_factory=dict)
    extras: dict[str, Any] = Field(default_factory=dict)


@dataclass(frozen=True)
class PolicyRef:
    """Lightweight handle stored on variant_sets and passed to judges."""

    policy_name: str
    policy_version: str


def strict_axes_for_policy(doc: PolicyDocument) -> frozenset[str]:
    """Strict axes from policy YAML; fallback to methodology defaults."""
    if doc.strict_axes:
        return frozenset(doc.strict_axes)
    raw = doc.extras.get("strict_axes")
    if isinstance(raw, list) and raw:
        return frozenset(str(x) for x in raw)
    return _DEFAULT_STRICT_AXES


def _policy_path(stem: str) -> Path:
    return POLICIES_DIR / f"{stem}.yaml"


def _stem_exists(stem: str) -> bool:
    return _policy_path(stem).is_file()


def discover_policy_stems() -> list[str]:
    """All loadable policy file stems (for validation and tests)."""
    stems: list[str] = list(_ROOT_STEMS)
    for subdir in ("families", "subjects"):
        folder = POLICIES_DIR / subdir
        if not folder.is_dir():
            continue
        for path in sorted(folder.glob("*.yaml")):
            stems.append(f"{subdir}/{path.stem}")
    return stems


def _policy_name_from_stem(stem: str) -> str:
    if stem == "_base":
        return "base"
    return stem.split("/")[-1]


def _deep_merge_dict(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = dict(base)
    for key, value in override.items():
        if (
            key in merged
            and isinstance(merged[key], dict)
            and isinstance(value, dict)
        ):
            merged[key] = _deep_merge_dict(merged[key], value)
        else:
            merged[key] = value
    return merged


def _load_yaml_raw(stem: str) -> dict[str, Any]:
    path = _policy_path(stem)
    if not path.is_file():
        raise FileNotFoundError(f"policy file not found: {path}")
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"policy {path.name} must be a YAML mapping")
    return data


def _load_policy_document_impl(stem: str, *, _stack: frozenset[str]) -> PolicyDocument:
    """Load a policy by file stem with ``extends`` merge (uncached)."""
    stack = _stack
    if stem in stack:
        raise ValueError(f"policy extends cycle: {' -> '.join((*stack, stem))}")

    raw = _load_yaml_raw(stem)
    extends = raw.get("extends")
    if extends is not None:
        parent_stem = str(extends).removeprefix("./").removesuffix(".yaml")
        parent = _load_policy_document_uncached(parent_stem, _stack=stack | {stem})
        merged_thresholds = _deep_merge_dict(parent.thresholds, raw.get("thresholds") or {})
        merged_extras = _deep_merge_dict(parent.extras, raw.get("extras") or {})
        strict_axes = raw.get("strict_axes") or parent.strict_axes
        raw = {
            **parent.model_dump(),
            **{
                k: v
                for k, v in raw.items()
                if k not in ("extends", "thresholds", "extras", "strict_axes")
            },
            "thresholds": merged_thresholds,
            "extras": merged_extras,
            "strict_axes": strict_axes,
        }
        raw.pop("extends", None)

    doc = PolicyDocument.model_validate(raw)
    expected_name = _policy_name_from_stem(stem)
    if doc.policy_name != expected_name:
        raise ValueError(
            f"{stem}.yaml policy_name must be {expected_name!r}, got {doc.policy_name!r}"
        )
    return doc


def _load_policy_document_uncached(stem: str, *, _stack: frozenset[str] | None = None) -> PolicyDocument:
    return _load_policy_document_impl(stem, _stack=_stack or frozenset())


@lru_cache(maxsize=128)
def _load_policy_document_cached(stem: str) -> PolicyDocument:
    return _load_policy_document_impl(stem, _stack=frozenset())


def load_policy_document(stem: str, *, _stack: frozenset[str] | None = None) -> PolicyDocument:
    """Load a policy by file stem with ``extends`` merge."""
    if _stack is None:
        return _load_policy_document_cached(stem)
    return _load_policy_document_impl(stem, _stack=_stack)


def resolve_policy_stem(
    subject: str,
    *,
    course_slug: str | None = None,
    method_family: str | None = None,
) -> str:
    """Return the YAML stem to load for a task/analyzer subject."""
    slug = resolve_subject_slug(subject) if subject else None
    entry = get_subject(slug) if slug else None
    family = method_family or (entry.method_family if entry else None)

    if slug and course_slug:
        course = course_slug.strip().lower()
        for candidate in (f"subjects/{slug}__{course}", f"subjects/{slug}_{course}"):
            if _stem_exists(candidate):
                return candidate

    if slug and _stem_exists(f"subjects/{slug}"):
        return f"subjects/{slug}"

    if slug in ("math", "english"):
        return slug

    if family and _stem_exists(f"families/{family}"):
        return f"families/{family}"

    return "_base"


def resolve_policy_for_subject(
    subject: str,
    *,
    course_slug: str | None = None,
    method_family: str | None = None,
) -> PolicyRef:
    """Pick the policy file for a task/analyzer subject string."""
    stem = resolve_policy_stem(
        subject,
        course_slug=course_slug,
        method_family=method_family,
    )
    doc = load_policy_document(stem)
    return PolicyRef(policy_name=doc.policy_name, policy_version=doc.policy_version)


def validate_all_policies() -> list[PolicyDocument]:
    """Load every discovered policy file; used by seed entrypoint and unit tests."""
    return [load_policy_document(stem) for stem in discover_policy_stems()]


def _stem_for_policy_name(policy_name: str) -> str:
    if policy_name == "base":
        return "_base"
    if policy_name in ("math", "english"):
        return policy_name
    if _stem_exists(f"families/{policy_name}"):
        return f"families/{policy_name}"
    if _stem_exists(f"subjects/{policy_name}"):
        return f"subjects/{policy_name}"
    return "_base"


def policy_summary_for_llm(ref: PolicyRef) -> str:
    """Compact policy fingerprint for optional judge prompt variables."""
    doc = load_policy_document(_stem_for_policy_name(ref.policy_name))
    return f"{doc.policy_name} v{doc.policy_version}: {doc.description}"
