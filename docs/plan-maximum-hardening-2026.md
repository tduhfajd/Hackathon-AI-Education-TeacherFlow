# Implementation Plan: Maximum Hardening (post all-subjects rollout)

> Составлен по `planning-and-task-breakdown`, `spec-driven-development`, `incremental-implementation`
> из `~/Repo-skills/agent-skills`. База: `docs/plan-all-russian-school-subjects-2026.md`,
> eng review `docs/plan-eng-review-all-russian-school-subjects-2026.md`, prod с `SUBJECTS_ALL_ENABLED=1`.

## Objective

Платформа предметов уже в prod (каталог 1–11, API, UI, family policies, smoke matrix).
Следующий этап — **измеримое качество генерации**, **честный UX бета/validated**, **расширение goldset**
и **операционная зрелость** без регресса math/english.

## Commands

```bash
pytest -m fast -q
pytest tests/unit/test_goldset_matrix.py tests/unit/test_subject_rollout.py -q
GOLDSET_TIER=smoke LLM_BACKEND=fake pytest tests/goldset.py -q   # structural, no network
GOLDSET_TIER=smoke LLM_BACKEND=gigachat make goldset-smoke       # live gate
make lint
make smoke
```

## Architecture decisions

1. **Smoke representatives** — явные `entry_id` в `matrix.yaml`, не «первый по алфавиту» (r01 хуже r02).
2. **Validated tiers** — `demo_subject_slugs` + `validated_method_families` в `/config/public`; UI бета по family.
3. **Goldset waves** — report-only → smoke stable → `blocking_subject_dirs` (см. `docs/goldset/ROADMAP.md`).
4. **Policy cache** — `lru_cache` на top-level `load_policy_document` (hot path judges/generator).
5. **Вертикальные срезы** — каждая фаза оставляет prod в рабочем состоянии.

## Task list

### Phase A: Smoke quality & matrix control (P0)

| ID | Task | Acceptance | Scope |
|----|------|------------|-------|
| A1 | `smoke_representatives` в `matrix.yaml` + loader | smoke tier использует pin; unit test | S |
| A2 | Pin `language_native` → `r02-spelling-stress` | smoke list shows r02 not r01 | S |
| A3 | Усилить `generator_guidance` для literature/informatics/safety open-answer | rules in prompt injection | S |
| A4 | Live smoke ≥12/13 (manual: `make goldset-smoke`) | report failures table | verify |

**Checkpoint A:** `pytest -m fast` green; smoke tier deterministic; live smoke retried.

### Phase B: Product honesty (P1)

| ID | Task | Acceptance | Scope |
|----|------|------------|-------|
| B1 | `validated_method_families` в API + `/config/public` | JSON field documented | S |
| B2 | UI: бета по `method_family`, не только slug | non-demo subjects show (бета) | S |
| B3 | Trust strip: policy fallback visible for non-demo | shows family policy name | M |
| B4 | Conditional subjects hint in form (already partial) | ORKSE/native language hint | S |

**Checkpoint B:** create task UI shows beta for experimental families only.

### Phase C: Goldset expansion (P1)

| ID | Task | Acceptance | Scope |
|----|------|------------|-------|
| C1 | Wave 2: +2 literature, +2 social_science YAML | dirs exist, schema valid | M |
| C2 | Wave 3: geography + physics smoke pins when fixtures exist | matrix pins updated | M |
| C3 | Promote `russian_language` to blocking after ≥80% live | `matrix.yaml` blocking dirs | S | ✅ |
| C4 | `GOLDSET_TIER=strict` in release checklist | ROADMAP § checklist + `make goldset-strict` | S | ✅ |

### Phase D: Engineering debt (P2)

| ID | Task | Acceptance | Scope |
|----|------|------------|-------|
| D1 | Policy loader `lru_cache` | test cache hit / same object | S |
| D2 | Extract `useSubjectCatalogSelection` hook | form ≤200 lines logic moved | M | ✅ |
| D3 | E2E: create task grade 6 + biology | integration test | M | ✅ |
| D4 | Subject metrics dashboard / log queries | success rate by subject_slug | L | ✅ (API + /stats table) |

### Phase E: Docs & help (P2)

| ID | Task | Acceptance | Scope |
|----|------|------------|-------|
| E1 | Help articles: multi-subject, grade-first | web + `help_pdf_bodies.py` sync | M | ✅ |
| E2 | `HACKATHON-DEMO.md` / README subjects | demo script 6 класс 15 предметов | S | ✅ |
| E3 | `make help-pdf` committed PDF | release step documented | S | ✅ |

## Risks

| Risk | Impact | Mitigation |
|------|--------|------------|
| Live goldset flaky on GigaChat | High | smoke pins + report-only; don't block CI on new dirs |
| Open-answer subjects fail judges | High | prefer MC fixtures in smoke; tighten generator rules |
| Over-promising in UI | Med | validated_method_families explicit |
| Policy cache stale in dev | Low | cache clear in tests via reload |

## Open questions

- Когда переводить `russian_language` в blocking CI — после 80% strict или smoke?
- Нужен ли отдельный `GIGACHAT_SCOPE` B2B на prod (сверить с ключом в `.env`)?

## Success criteria (program level)

- [x] Smoke tier: pinned representatives; live pass 13/13 families
- [x] Blocking math/english/russian_language ≥80% (russian promoted after live 5/5)
- [x] UI distinguishes demo vs beta-by-family
- [x] ROADMAP wave 2 fixtures landed (+2 literature, +2 social_science dirs)
- [x] Release checklist executable in `docs/goldset/ROADMAP.md` (incl. strict tier)

## Implementation status

| Phase | Status |
|-------|--------|
| A | **done** (A1–A4; live smoke 13/13) |
| B | **done** (B1–B4) |
| C | **done** (C1 wave 2; C3–C4) |
| D | **partial** (D1–D3 done; D4 metrics deferred) |
| E | **done** (E1–E3) |
