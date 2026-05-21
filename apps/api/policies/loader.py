"""Load and resolve versioned difficulty policies from YAML on disk.

Policies are the source of truth in git (`apps/api/policies/*.yaml`).
`variant_sets.policy_name` + `policy_version` record which policy ran for
a generation — see docs/difficulty-methodology.md §5 and CLAUDE.md §3.

Selection (§5.2):
  - analyzer/profile subject `math` → math.yaml (extends _base)
  - `english` → english.yaml
  - `unknown` or any other task subject → _base.yaml
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field

POLICIES_DIR = Path(__file__).resolve().parent

# File stems (not policy_name) — `_base.yaml` is the subject-agnostic default.
_POLICY_FILES = ("_base", "math", "english")


class PolicyDocument(BaseModel):
    """Parsed policy YAML after optional `extends` merge."""

    policy_name: str = Field(min_length=1, max_length=50)
    policy_version: str = Field(min_length=1, max_length=20)
    description: str = ""
    extends: str | None = None
    thresholds: dict[str, Any] = Field(default_factory=dict)
    verdict_rules: dict[str, str] = Field(default_factory=dict)
    repair_policy: dict[str, Any] = Field(default_factory=dict)
    extras: dict[str, Any] = Field(default_factory=dict)


@dataclass(frozen=True)
class PolicyRef:
    """Lightweight handle stored on variant_sets and passed to judges."""

    policy_name: str
    policy_version: str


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
    path = POLICIES_DIR / f"{stem}.yaml"
    if not path.is_file():
        raise FileNotFoundError(f"policy file not found: {path}")
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"policy {path.name} must be a YAML mapping")
    return data


def load_policy_document(stem: str, *, _stack: frozenset[str] | None = None) -> PolicyDocument:
    """Load a policy by file stem (`_base`, `math`, `english`) with extends merge."""
    stack = _stack or frozenset()
    if stem in stack:
        raise ValueError(f"policy extends cycle: {' -> '.join((*stack, stem))}")

    raw = _load_yaml_raw(stem)
    extends = raw.get("extends")
    if extends is not None:
        parent_stem = str(extends).removeprefix("./").removesuffix(".yaml")
        parent = load_policy_document(parent_stem, _stack=stack | {stem})
        merged_thresholds = _deep_merge_dict(parent.thresholds, raw.get("thresholds") or {})
        merged_extras = _deep_merge_dict(parent.extras, raw.get("extras") or {})
        raw = {
            **parent.model_dump(),
            **{k: v for k, v in raw.items() if k not in ("extends", "thresholds", "extras")},
            "thresholds": merged_thresholds,
            "extras": merged_extras,
        }
        raw.pop("extends", None)

    doc = PolicyDocument.model_validate(raw)
    expected_name = "base" if stem == "_base" else stem
    if doc.policy_name != expected_name:
        raise ValueError(
            f"{stem}.yaml policy_name must be {expected_name!r}, got {doc.policy_name!r}"
        )
    return doc


def resolve_policy_for_subject(subject: str) -> PolicyRef:
    """Pick the policy file for an analyzer/task subject string."""
    normalized = (subject or "").strip().lower()
    if normalized == "math":
        stem = "math"
    elif normalized == "english":
        stem = "english"
    else:
        stem = "_base"
    doc = load_policy_document(stem)
    return PolicyRef(policy_name=doc.policy_name, policy_version=doc.policy_version)


def validate_all_policies() -> list[PolicyDocument]:
    """Load every known policy file; used by seed entrypoint and unit tests."""
    return [load_policy_document(stem) for stem in _POLICY_FILES]


def _stem_for_policy_name(policy_name: str) -> str:
    if policy_name == "base":
        return "_base"
    if policy_name in ("math", "english"):
        return policy_name
    return "_base"


def policy_summary_for_llm(ref: PolicyRef) -> str:
    """Compact policy fingerprint for optional judge prompt variables."""
    doc = load_policy_document(_stem_for_policy_name(ref.policy_name))
    return f"{doc.policy_name} v{doc.policy_version}: {doc.description}"
