# Gold-set methodology

> Authored 2026-05-19 (Day 0). The gold-set is the **methodology gate**: pytest fails if pass-rate <80% on this set, so it is the single most load-bearing artifact in the repo. Edit only via PR + `make goldset` re-run.

## What this is

A frozen set of 15 hand-curated `(original_task, reference_variant)` pairs — 10 math (5-6 класс) + 5 english (A2) — where we already agree what a "good" variant looks like. Each entry encodes:

1. **The original task** (what a teacher would paste in).
2. **The difficulty profile** the analyzer MUST extract from it (gold-truth labels).
3. **One reference variant** that the 3-judge ensemble MUST accept (proves the system can recognize "yes, this is equivalent").
4. **Rejection cases** (1-2 per entry) — variants the judges MUST reject, with the expected reject-reason.

## Why 15 (not 50, not 5)

- 5 is too small — one bad call tanks the gate.
- 50 is too slow — Day-6 prompt iteration needs `pytest -m goldset` to finish in <2 minutes; ~50 entries × 4 LLM calls per entry × 1.5s/call = 5 minutes minimum.
- 15 entries × 4 calls = ~90 LLM calls per run. With concurrency=8, ~12 wall-clock seconds + judge variance. Fits the inner loop.

## Subject + level scope (locked Day 0)

| Subject | Level | Count | Source curriculum |
|---|---|---|---|
| Math | 5-6 класс | 10 | Виленкин 5-6 класс + типовые ВПР задачи |
| English | A2 (CEFR) | 5 | Cambridge KET + типовые упражнения УМК Spotlight 5-6 |

Out-of-scope for MVP: 7+ класс math, B1+ English, physics, chemistry, history. Adding a subject means adding ≥3 gold-set entries, not just running it through the pipeline.

## File layout

```
docs/goldset/
├── README.md              ← this file
├── QUALITY-GUARANTEE.md   ← policy: CI по всем предметам каталога
├── matrix.yaml            ← eval tiers + blocking subject dirs (v2.0 = full catalog)
├── schema.md              ← YAML schema spec (single source of truth)
├── math/
│   ├── m01-fractions-mult.yaml
│   ├── m02-percent-discount.yaml
│   └── ... (10 total)
├── english/
│   ├── e01-present-simple.yaml
│   └── ... (5 total)
├── russian_language/      ← blocking (5)
├── literature/            ← smoke (l01)
├── history/               ← smoke, social_science
├── biology/               ← smoke, natural_science
├── informatics/           ← smoke
├── music/                 ← smoke, arts
├── technology/            ← smoke
├── physical_education/    ← smoke
├── obzr/                  ← smoke, safety
├── individual_project/    ← smoke, project
└── elective_profile/      ← smoke, generic
```

Future subjects add a sibling directory (`docs/goldset/<subject_slug>/`) and must be
listed in `blocking_subject_dirs` in `matrix.yaml`. As of v2.0, **all 26 catalog slugs**
are blocking — see `QUALITY-GUARANTEE.md`.

Filename convention: `{subject-prefix}{NN}-{slug}.yaml`. Prefix `m` math, `e` english, `r` russian_language. NN is zero-padded — gold-set order is stable across runs.

## YAML schema (summary; full spec in `schema.md`)

```yaml
id: m01-fractions-mult
subject: math               # math | english
level: "5-6"                # math grade range OR cefr level
source: viilenkin-5         # informal provenance label
original_task:
  text: |
    Найдите 3/4 от числа 60.
  expected_answer: "45"
  expected_profile:
    steps: 2
    operations: ["умножение", "деление"]
    bloom_level: apply
    lexical_complexity: A2
    answer_form: число
    numeric_range_class: int_0_100
    solution_uniqueness: unique
reference_variant:
  text: |
    Найдите 2/5 от числа 35.
  expected_answer: "14"
  why_accepted: "Same axis profile (steps=2, mult+div, apply, число); different numbers."
rejection_cases:
  - text: |
      Найдите 3/4 от числа 60 и затем прибавьте 7.
    expected_reject_reason: step_delta
    note: "Steps changed 2→3 (added '+7')."
  - text: |
      Find 3/4 of 60.
    expected_reject_reason: lexical_jump
    note: "Language switch ru→en violates lexical_complexity axis."
```

The `expected_profile` is what `AnalyzerJudge` MUST return when fed `original_task.text`. The `reference_variant` is what all 3 judges MUST vote PASS on. Each `rejection_cases` entry MUST get vetoed by the named judge (mapped via `expected_reject_reason`).

## Reject-reason taxonomy (binds to antipattern bench in `docs/antipatterns/`)

| reason | which judge catches it | example |
|---|---|---|
| `answer_collision` | StructuralJudge | Variant has the same numeric answer as original (e.g. both `=45`) |
| `step_delta` | DifficultyJudge | Step count changed by ≥2 |
| `bloom_drift` | DifficultyJudge | `apply` → `analyze` (stricter axis change) |
| `lexical_jump` | DifficultyJudge | Lexical level shifted ≥1 CEFR step |
| `duplicate_phrasing` | SemanticJudge | Variant is a near-paraphrase, not a true variant |
| `answer_unverifiable` | StructuralJudge | Variant has no unique answer (math) or grammatical error (english) |

A new reason = new column in the antipattern bench AND a new test case here. Don't add reasons opportunistically.

## Eval tiers (phase 7)

| Tier | Command | Scope |
|---|---|---|
| `smoke` | `GOLDSET_TIER=smoke pytest tests/goldset.py` | One fixture per `method_family` present |
| `coverage` | default / `make goldset` (live) | All YAMLs under blocking dirs (26 catalog slugs, 47 fixtures) |
| `strict` | `GOLDSET_TIER=strict pytest tests/goldset.py` | Every subject directory |

After the run, pytest prints a per-family table (pass / skip / report-only fail).

## Pass criteria (the pytest gate)

```python
# tests/goldset.py — fails CI if either threshold breached (blocking subjects only).
GOLDSET_PASS_THRESHOLD = 0.80   # ≥80% of reference_variants accepted by majority vote
ANTIPATTERN_REJECT_THRESHOLD = 0.80  # ≥80% of rejection_cases vetoed by expected judge
```

Both thresholds at 80%, not 100%, because:
- LLM judges have variance — flaky 100% gates produce more false alarms than caught regressions.
- The screencast shows 14/15 pass and 6/7 reject — that's the bar reviewers will see.
- Below 80% is a real regression; above 80% is good enough for hackathon.

## When to regenerate fixtures

Run `python scripts/regen_goldset.py` after:
- Editing any prompt in `apps/api/prompts/`
- Editing any policy YAML in `apps/api/policies/`
- Bumping `policy_version` in `_base.yaml`

The script re-records LLM responses into `tests/cassettes/` so unit tests stay deterministic. Don't hand-edit cassettes.

## What this gold-set does NOT cover

- **Multi-page worksheets.** OCR + multi-task pipeline tested separately.
- **Variant set diversity.** N=10 fan-out is a separate test (smoke-only on Day 8).
- **Repair loop.** Tested via dedicated `test_repair_loop.py`, not here — repair changes profiles by design.
- **Russian Cyrillic typography in PDF export.** Tested via `test_export_pdf_cyrillic.py` on Day 1.

## Owners

This file + the 15 YAMLs are the only artifacts in the repo where Claude is allowed to generate domain content (math problems, English exercises) on its own initiative. Everywhere else: code first, content via gold-set fixtures.
