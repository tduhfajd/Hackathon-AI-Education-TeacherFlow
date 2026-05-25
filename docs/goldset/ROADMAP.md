# Goldset expansion roadmap (post phase 7)

Phase 7 wired discovery and tiers; **new YAML fixtures** are added per
`docs/plan-all-russian-school-subjects-2026.md` §7 table as human-curated pairs.

## Blocking today (`matrix.yaml`)

- `math/` — 10 entries
- `english/` — 5 entries

## Next waves (report-only until stable)

| method_family | Target dir | Planned count |
|---|---|---:|
| language_native | `russian_language/` | 5 (2 in repo — report-only) |
| literature | `literature/` | 4 |
| social_science | `history/`, `social_studies/` | 6 |
| natural_science | `biology/`, `geography/`, … | 8 |
| informatics | `informatics/` | 4 |
| arts | `music/`, `visual_art/` | 4 |
| technology / safety / pe / project | mixed | 8 |

After each wave: run `make goldset` live, then add dir to `blocking_subject_dirs` in
`matrix.yaml`.
