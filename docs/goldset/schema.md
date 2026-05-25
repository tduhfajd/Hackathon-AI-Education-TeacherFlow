# Gold-set YAML schema (v1, multi-subject)

Structure of every file under `docs/goldset/<subject-dir>/*.yaml`. Loaded by
`tests/goldset.py`, `apps/api/eval/goldset_matrix.py`, and prompt eval tooling.
Human-curated pairs only — do not auto-edit `docs/goldset/*.yaml` without
methodology sign-off (see `CLAUDE.md`).

## Layout

```
docs/goldset/
  matrix.yaml          # blocking dirs + tier definitions
  ROADMAP.md           # expansion waves
  math/*.yaml
  english/*.yaml
  russian_language/*.yaml
  biology/*.yaml
  …                    # one directory per catalog slug (see catalog.yaml)
```

Discovery walks **every** subdirectory of `docs/goldset/` (except `matrix.yaml`).
`tests/goldset.py` passes `task_subject` and `grade_level` from each file into
the live pipeline.

## CI tiers (`matrix.yaml`)

| Tier | Scope | Fails CI when |
|---|---|---|
| `smoke` | One entry per `method_family` (lowest `entry_id` per family) | Blocking dirs only |
| `coverage` | All fixtures in `blocking_subject_dirs` | Blocking dirs only |
| `strict` | Every fixture in every subject dir | Blocking dirs only |

**Blocking today (matrix v2.0):** all 26 catalog slugs — each dir has ≥1 fixture;
≥80% pass rate required on PR for every entry in `coverage` tier.

**Report-only:** only dirs *not* listed in `blocking_subject_dirs` when
`SUBJECTS_REPORT_ONLY_GOLDSET=1` (default). With full catalog blocking, new failures
fail CI — see `QUALITY-GUARANTEE.md`.

Add fixtures before adding a new catalog slug; run live `make goldset` before merge.

## Top-level fields

| field | type | required | notes |
|---|---|---|---|
| `id` | string | ✅ | Stable id; usually matches filename stem (e.g. `b01-kingdom-fungi`). |
| `subject` | string | ✅ | **Catalog slug** from `apps/api/subjects/catalog.yaml` (`biology`, `russian_language`, `math`, `english`, …). |
| `level` | string | ✅ | Grade band (`"5-6"`, `"7-9"`) or single grade (`"6"`, `"8"`). English may use CEFR (`"A2"`, `"B1"`). |
| `source` | string | ✅ | Provenance label (textbook, VPR, etc.) — informal, not validated. |
| `original_task` | object | ✅ | See below. |
| `reference_variant` | object | ✅ | See below. |
| `rejection_cases` | list[object] | ✅ | Min 1, max 3. See below. |

### Directory vs `subject` field

- Prefer `subject-dir/` name = catalog slug (`biology/`, `russian_language/`).
- Legacy dirs `math/` and `english/` remain valid; `subject` in YAML must still
  be `math` or `english`.
- `yaml_subject` in tests comes from the `subject:` field, not the folder name.

## `original_task`

| field | type | required | notes |
|---|---|---|---|
| `text` | multiline string | ✅ | Task as a teacher would paste it. |
| `expected_answer` | string | ✅ | Canonical answer (number, choice index, short text, etc.). |
| `expected_profile` | object | ✅ | Gold-truth difficulty profile (see axes). |

## `reference_variant`

| field | type | required | notes |
|---|---|---|---|
| `text` | multiline string | ✅ | A variant all judges must accept at same difficulty. |
| `expected_answer` | string | ✅ | |
| `why_accepted` | string | ✅ | One sentence for human review; not used by tests. |

## `rejection_cases[*]`

| field | type | required | notes |
|---|---|---|---|
| `text` | multiline string | ✅ | A variant that must be vetoed. |
| `expected_reject_reason` | enum | ✅ | `answer_collision`, `step_delta`, `bloom_drift`, `lexical_jump`, `duplicate_phrasing`, `answer_unverifiable`. |
| `note` | string | ✅ | One sentence explaining the violation. |

## Axis spec for `expected_profile`

### Common axes (all subjects)

| axis | type | values |
|---|---|---|
| `steps` | int | 1–10 |
| `operations` | list[string] | Subject-specific skill tags (e.g. `["пунктуация"]`, `["present-simple"]`, `["классификация"]`). |
| `bloom_level` | enum | `remember` \| `understand` \| `apply` \| `analyze` \| `evaluate` |
| `lexical_complexity` | enum | `A1` \| `A2` \| `B1` \| `B2` (CEFR-style; use for all subjects in fixtures). |
| `answer_form` | enum | `число` \| `выражение` \| `выбор` \| `открытый` \| `список` \| `текст` |

### Math-only axes (optional elsewhere)

| axis | type | values |
|---|---|---|
| `numeric_range_class` | enum | `int_0_10` \| `int_0_100` \| … |
| `solution_uniqueness` | enum | `unique` \| `set` \| `none` |

### English-only axes

| axis | type | values |
|---|---|---|
| `cefr_level` | enum | `A1`–`B2` |
| `grammar_targets` | list[string] | e.g. `["present-simple"]` |

Non-math entries should omit math-only axes; non-english entries omit english-only
axes. The live analyzer may infer a broader profile; goldset `expected_profile`
is the human truth for eval.

## Validation rules (human + tests)

1. `id` is unique across the repo.
2. `subject` matches catalog slug and is consistent with `method_family` (via catalog).
3. Required common axes present in `expected_profile`.
4. At least one `rejection_cases` entry with a valid `expected_reject_reason`.
5. `original_task.expected_answer` ≠ `reference_variant.expected_answer`.
6. Pipeline pass rate ≥80% per entry when run live (`make goldset` / CI gate).

## Commands

```bash
# Fast matrix/unit (no LLM)
pytest tests/unit/test_goldset_matrix.py -m fast -q

# Blocking gate (math + english, live GigaChat in CI)
make goldset

# Smoke — one case per method family (report-only subjects tracked)
GOLDSET_TIER=smoke make goldset-smoke

# Full catalog of fixtures (report-only failures may skip)
GOLDSET_TIER=strict pytest tests/goldset.py -q
```

## Schema version bumps

Breaking changes require `schema_version: 2` on every YAML, a migration script,
and updated tests. Optional new axes or reject reasons do not bump version.
