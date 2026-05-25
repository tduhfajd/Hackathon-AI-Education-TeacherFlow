# Goldset expansion roadmap (post phase 7)

Phase 7 wired discovery and tiers; **new YAML fixtures** are added per
`docs/plan-all-russian-school-subjects-2026.md` §7 table as human-curated pairs.

## Blocking today (`matrix.yaml`)

- `math/` — 10 entries
- `english/` — 5 entries

## Next waves (report-only until stable)

| method_family | Target dir | Planned count |
|---|---|---:|
| language_native | `russian_language/` | 5 (report-only) |
| literature | `literature/` | 4 |
| social_science | `history/`, `social_studies/` | 6 |
| natural_science | `biology/`, `geography/`, … | 8 |
| informatics | `informatics/` | 4 |
| arts | `music/`, `visual_art/` | 4 |
| technology / safety / pe / project | mixed | 8 |

After each wave: run `make goldset` live, then add dir to `blocking_subject_dirs` in
`matrix.yaml`.

## Release checklist (before `SUBJECTS_ALL_ENABLED=1` in prod)

1. `curl …/config/public` — flags match intent (`subjects_all_enabled`, catalog on).
2. `pytest tests/unit/test_subject_rollout.py tests/unit/test_subjects_api.py -m fast -q`
3. `GOLDSET_TIER=smoke LLM_BACKEND=gigachat make goldset-smoke` — blocking math/english pass; note report-only failures.
4. `make goldset` — blocking dirs ≥80% (CI gate).
5. Optional: `GOLDSET_TIER=strict pytest tests/goldset.py` before major prompt/policy bumps.

Fixture authoring rules: `docs/goldset/schema.md`.
