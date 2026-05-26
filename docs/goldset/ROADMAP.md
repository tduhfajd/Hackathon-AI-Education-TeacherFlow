# Goldset expansion roadmap (post phase 7)

**Идеальный goldset (цели, архетипы, волны):** [`IDEAL-GOLDSET.md`](IDEAL-GOLDSET.md) · шаблон пары: [`TEMPLATE.yaml`](TEMPLATE.yaml).

Phase 7 wired discovery and tiers. **Catalog coverage (2026-05-25):** every slug in
`apps/api/subjects/catalog.yaml` has ≥1 fixture; all 26 dirs are **blocking** in
`matrix.yaml` v2.0.

## Blocking today (`matrix.yaml` v2.0)

All 26 catalog subject directories — **50 fixtures** total (wave 1 ideal: +3 goldset, +2 antipatterns). See `QUALITY-GUARANTEE.md`.

| Slug | Entries (approx.) |
|------|-------------------|
| math | 10 |
| english | 5 |
| russian_language | 5 → **6** (wave 1: +r06-participle-choice) |
| biology, chemistry | 1 → **2** each (wave 1: +b02, +ch02) |
| biology, history, literature, … | 1–3 each |
| antipatterns | 7 → **9** (wave 1: +a08, +a09) |

## Growing depth (not blocking scope)

Add more YAML per subject (target counts in
`docs/plan-all-russian-school-subjects-2026.md` §7) without removing slug from
`blocking_subject_dirs`.

## Release checklist (before prod flag changes)

1. `curl …/config/public` — flags match intent (`subjects_all_enabled`, catalog on).
2. `pytest tests/unit/test_subject_rollout.py tests/unit/test_subjects_api.py -m fast -q`
3. **Smoke (fast family sweep):**
   ```bash
   GOLDSET_TIER=smoke TF_ALLOW_LIVE_LLM=1 LLM_BACKEND=gigachat GIGACHAT_ASYNC=1 pytest tests/goldset.py -q
   ```
4. **Coverage (CI gate — full catalog):**
   ```bash
   make goldset
   # or: GOLDSET_TIER=coverage LLM_BACKEND=gigachat GIGACHAT_ASYNC=1 pytest tests/goldset.py -q
   ```
   Requires ≥80% pass rate on **all** fixtures in blocking dirs (26 subjects).
5. **Strict (same as coverage when all dirs blocking):**
   ```bash
   GOLDSET_TIER=strict TF_ALLOW_LIVE_LLM=1 LLM_BACKEND=gigachat GIGACHAT_ASYNC=1 pytest tests/goldset.py -q
   ```

After prompt/policy changes: `scripts/regen_goldset.py` + commit `tests/cassettes/`.

Fixture authoring rules: `docs/goldset/schema.md`.

Smoke pins: `matrix.yaml` → `smoke_representatives`.
