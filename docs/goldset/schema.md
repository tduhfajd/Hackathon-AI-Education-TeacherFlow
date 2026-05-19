# Gold-set YAML schema (v1)

Single source of truth for the structure of every file under `docs/goldset/{math,english}/*.yaml`. Loaded by `scripts/eval_prompt.py` and `tests/goldset.py`. Schema version bumps require migrating all 15 fixtures in the same PR.

## Top-level fields

| field | type | required | notes |
|---|---|---|---|
| `id` | string | ✅ | Matches filename without `.yaml`. Stable across runs. |
| `subject` | enum `math` \| `english` | ✅ | Routes to subject-specific policy axes. |
| `level` | string | ✅ | Math: `"5-6"`. English: `"A1"` \| `"A2"` \| `"B1"`. |
| `source` | string | ✅ | Informal — `viilenkin-5`, `vpr-2024`, `spotlight-5`, `cambridge-ket`. Used for provenance, not validation. |
| `original_task` | object | ✅ | See below. |
| `reference_variant` | object | ✅ | See below. |
| `rejection_cases` | list[object] | ✅ | Min 1, max 3. See below. |

## `original_task`

| field | type | required | notes |
|---|---|---|---|
| `text` | multiline string | ✅ | The task as a teacher would paste it. Russian prose for math; English prose for english. |
| `expected_answer` | string | ✅ | The unique answer (math) or expected grammatical form (english). String to allow `"45"`, `"3/4"`, `"isn't"`, etc. |
| `expected_profile` | object | ✅ | Gold-truth difficulty profile. See axis spec below. |

## `reference_variant`

| field | type | required | notes |
|---|---|---|---|
| `text` | multiline string | ✅ | A variant that all 3 judges MUST accept. |
| `expected_answer` | string | ✅ | |
| `why_accepted` | string | ✅ | One sentence — why this variant preserves the profile. Used by humans during review, not by tests. |

## `rejection_cases[*]`

| field | type | required | notes |
|---|---|---|---|
| `text` | multiline string | ✅ | A variant that MUST be vetoed. |
| `expected_reject_reason` | enum | ✅ | One of: `answer_collision`, `step_delta`, `bloom_drift`, `lexical_jump`, `duplicate_phrasing`, `answer_unverifiable`. |
| `note` | string | ✅ | One sentence explaining the violation. |

## Axis spec for `expected_profile`

### Common axes (both subjects)

| axis | type | values |
|---|---|---|
| `steps` | int | 1-10 (typical: 1-5 for 5-6 класс / A2) |
| `operations` | list[string] | math: `["сложение", "вычитание", "умножение", "деление", "сравнение", "уравнение"]`. english: `["present-simple", "past-simple", "articles", "plurals", ...]` |
| `bloom_level` | enum | `remember` \| `understand` \| `apply` \| `analyze` \| `evaluate` |
| `lexical_complexity` | enum | `A1` \| `A2` \| `B1` \| `B2` |
| `answer_form` | enum | `число` \| `выражение` \| `выбор` \| `открытый` |

### Math-only axes

| axis | type | values |
|---|---|---|
| `numeric_range_class` | enum | `int_0_10` \| `int_0_100` \| `int_0_1000` \| `frac_simple` \| `decimal_2dp` |
| `solution_uniqueness` | enum | `unique` \| `set` \| `none` |

### English-only axes

| axis | type | values |
|---|---|---|
| `cefr_level` | enum | `A1` \| `A2` \| `B1` \| `B2` (matches `lexical_complexity` for english but tracked separately for grammar precision) |
| `grammar_targets` | list[string] | e.g. `["present-simple", "third-person-s"]` |

Math entries omit `cefr_level` and `grammar_targets`. English entries omit `numeric_range_class` and `solution_uniqueness`. The loader validates this — mixing axes across subjects raises `SchemaError`.

## Validation rules (enforced at load time)

1. `id` matches filename stem.
2. `subject` matches parent directory (`math/` or `english/`).
3. All required axes for the subject are present in `expected_profile`.
4. `bloom_level` ≤ `apply` for `level=A2` and `level="5-6"` (sanity — these are 5-6 grade / A2 problems).
5. At least 1 rejection case per entry; each `expected_reject_reason` from the taxonomy.
6. `original_task.expected_answer` and `reference_variant.expected_answer` must differ (otherwise it's an `answer_collision` antipattern, not a reference variant).

Loader location: `apps/api/goldset/loader.py` (Day 1 work). For Day 0 the schema is human-validated only.

## Schema version bumps

Bump rule: any breaking change (renamed axis, removed enum value, restructured object) requires:
1. New `schema_version: 2` field at top of every YAML.
2. Migration script in `scripts/migrate_goldset_v1_to_v2.py`.
3. Updated `tests/goldset.py` to assert version.

Non-breaking additions (new optional axis, new reject-reason that doesn't replace existing) don't bump the version.
