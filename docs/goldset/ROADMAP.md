# Goldset expansion roadmap (post phase 7)

Phase 7 wired discovery and tiers; **new YAML fixtures** are added per
`docs/plan-all-russian-school-subjects-2026.md` §7 table as human-curated pairs.

## Blocking today (`matrix.yaml`)

- `math/` — 10 entries
- `english/` — 5 entries
- `russian_language/` — 5 entries (promoted 2026-05-25 after live 5/5 @ 100%)

## Next waves (report-only until stable)

| method_family | Target dir | Planned count |
|---|---|---:|
| language_native | `russian_language/` | 5 (**blocking** — see above) |
| literature | `literature/` | 4 (3 landed: l01–l03) |
| social_science | `history/`, `geography/`, `social_studies/` | 6 (3 landed: h01–h02, g01) |
| natural_science | `biology/`, `geography/`, `physics/` | 8 (4 landed: b01, g01, p01) |
| informatics | `informatics/` | 4 |
| arts | `music/`, `visual_art/` | 4 |
| technology / safety / pe / project | mixed | 8 |

After each wave: run `make goldset` live, then add dir to `blocking_subject_dirs` in
`matrix.yaml`.

## Release checklist (before `SUBJECTS_ALL_ENABLED=1` in prod)

1. `curl …/config/public` — flags match intent (`subjects_all_enabled`, catalog on).
2. `pytest tests/unit/test_subject_rollout.py tests/unit/test_subjects_api.py -m fast -q`
3. **Smoke (fast family sweep):**
   ```bash
   GOLDSET_TIER=smoke TF_ALLOW_LIVE_LLM=1 LLM_BACKEND=gigachat GIGACHAT_ASYNC=1 pytest tests/goldset.py -q
   ```
   Blocking dirs must pass; note report-only failures in the session table.
4. **Coverage (CI gate — blocking dirs only):**
   ```bash
   make goldset
   # or: GOLDSET_TIER=coverage LLM_BACKEND=gigachat GIGACHAT_ASYNC=1 pytest tests/goldset.py -q
   ```
   Requires ≥80% pass rate on `math`, `english`, `russian_language` (see `matrix.yaml`).
5. **Strict (full catalog — before prompt/policy bumps):**
   ```bash
   GOLDSET_TIER=strict TF_ALLOW_LIVE_LLM=1 LLM_BACKEND=gigachat GIGACHAT_ASYNC=1 pytest tests/goldset.py -q
   ```
   Runs every fixture under `docs/goldset/*/`; failures in non-blocking dirs are report-only
   when `SUBJECTS_REPORT_ONLY_GOLDSET=1` (default). Use to triage new YAML waves before promotion.

Fixture authoring rules: `docs/goldset/schema.md`.

Smoke pins: `matrix.yaml` → `smoke_representatives` (see `docs/plan-maximum-hardening-2026.md` Phase A).
