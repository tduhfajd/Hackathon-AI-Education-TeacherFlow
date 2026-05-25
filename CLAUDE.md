# TeacherFlow — Routing for AI Agents

> Read this file before touching code. It is the contract between human orchestrator
> and AI agents (Claude Code, Codex, GPT) working on this repository.

## What this project is

ИИ-генератор N вариантов одного учебного задания (Кейс 4 хакатона СберОбразования
× Школа 21). Учитель загружает эталон, сервис генерирует 2–10 вариантов «той же
сложности» с контролем через 5-метричный difficulty profile + 3 LLM-судей с
голосованием. Detail spec: `instructions-and-cases/plan.md` + `instructions-and-cases/task.md`.

**Demo subjects:** математика 5–9 класс + английский A2–B1.
**LLM:** GigaChat Pro + Lite (production, CI, dev-loop). См. `docs/day-0-proof-kit.md`.

## Where things live

| You need to… | Look here |
|---|---|
| Understand the plan / Day-by-day roadmap | `instructions-and-cases/plan.md` |
| Understand the case / customer requirements | `instructions-and-cases/task.md`, `instructions-and-cases/Требования.md` |
| Methodology — difficulty profile, judges, voting | `docs/difficulty-methodology.md` |
| Pipeline speed / hybrid AIG plan (hackathon) | `docs/pipeline-speed-optimization-plan.md` |
| Product research — barriers, variation strategies | `docs/research.md` |
| UI design system (tokens, do/don't) | `DESIGN.md` |
| Day 0 deliverables / dev-loop overview | `docs/day-0-proof-kit.md` |
| CI / runner setup | `docs/ci-runner-setup.md` |
| Branch & merge policy | `docs/repository-policy.md` |
| Gold-set fixtures (15 pairs: 10 math + 5 english) | `docs/goldset/` |
| Antipattern fixtures (7 must-reject) | `docs/antipatterns/` |
| LLM clients (fake / recorded / gigachat dispatcher) | `apps/api/llm/` |
| Prompt templates | `apps/api/prompts/*.md` (Day 1+) |
| Prompt evaluation fixtures (input/expected pairs) | `apps/api/prompts/fixtures/` |
| YAML difficulty policies (math, english, _base) | `apps/api/policies/` (Day 1+) |
| Pipeline orchestration (analyzer → generator → judges → voting → repair) | `apps/api/pipeline/` (Day 2+) |
| Database models + Alembic migrations | `apps/api/db/` (Day 1+) |
| Inner-loop CLI (single prompt × single fixture, <3 sec) | `scripts/eval_prompt.py` |
| Fixture regeneration after methodology change | `scripts/regen_goldset.py` |
| Smoke / health / readiness checks | `scripts/smoke.py` (Day 1+) |
| Subject rollout flags (no live goldset) | `docs/subject-rollout.md`, `make rollout-check` |
| Production deploy (nginx + LE, pet-server) | `docs/deploy.md`, `infra/docker-compose.prod.yml` |
| Help center (public `/help`, PDF export) | `docs/help-center.md`, `docs/help-center-spec.md` |
| Help article bodies (web) | `apps/web/content/help/*.tsx` |
| Help PDF bodies (must sync with web) | `scripts/help_pdf_bodies.py` — run `make help-pdf` before release |
| Goldset + antipattern pytest gate | `tests/goldset.py`, `tests/antipattern.py` (Day 1+) |
| Recorded LLM cassettes for deterministic tests | `tests/cassettes/` |

## Contracts you MUST follow

1. **All LLM calls go through `apps.api.llm.LLMClient.call(schema=PydanticModel, ...)`.**
   No raw `httpx.post` to GigaChat outside `apps/api/llm/`. This is
   what makes the test bench swappable (`LLM_BACKEND=fake|recorded|gigachat`)
   and the goldset gate enforceable. See `docs/day-0-proof-kit.md`.

2. **Promt versioning.** Every prompt file under `apps/api/prompts/` has frontmatter:
   `version`, `last_updated`, `target_subjects`. Bump version on any semantic change
   that could move goldset pass-rate. The `variant_sets.prompt_versions_json` column
   records which versions ran for each generation — needed for Day-13 debugging.

3. **Policy versioning.** YAML files under `apps/api/policies/` carry `policy_name`
   and `policy_version`. Bump version on any threshold or axis change. Recorded in
   `variant_sets.policy_name` + `variant_sets.policy_version`.

4. **No blocking workers.** Generation runs as `asyncio.Task` with row in
   `generation_jobs`; UI polls `GET /generation_jobs/{id}` every 2 sec. Do **NOT**
   use FastAPI `BackgroundTasks` (blocks worker), Celery, or RQ (overkill).

5. **Concurrency + budget guards** (plan §1.2 / E3):
   - Global `asyncio.Semaphore(8)` on all GigaChat calls.
   - Per-request wall-clock budget: 60 sec.
   - Per-`variant_set` retry budget: 4 (NOT 2 per variant — would explode at N=10).

6. **Idempotency.** `variant_sets.idempotency_key = hash(task_id, params_json, user_id)`.
   Polling clients must never spawn parallel pipelines.

7. **Correlation ID.** Middleware sets `X-Request-ID`; threaded into every log line
   and LLM call. Required for tracing failed generations.

8. **Goldset gate is non-negotiable.** CI runs `LLM_BACKEND=gigachat GIGACHAT_ASYNC=1
   pytest tests/goldset.py tests/antipattern.py` on every PR. Pass-rate <80% on goldset
   OR reject-rate <80% on antipatterns = blocked PR. If you change a prompt or policy,
   run the gate locally with `make goldset` before pushing.

9. **`pytest -m fast` runs in <5 sec.** Pre-commit hook depends on this. Unit tests
   on parsers, voting logic, schema validation. Goldset + integration are NOT marked
   `fast`.

10. **Help center dual source.** Web prose lives in `apps/web/content/help/*.tsx`;
    PDF prose in `scripts/help_pdf_bodies.py`. Editing articles requires syncing both,
    then `make help-pdf` and committing `apps/web/public/help/teacherflow-help.pdf`.
    See `docs/help-center.md`.

## Do NOT touch

- `docs/goldset/*.yaml` — human-curated truth. Edit only when methodology actually
  changes, then bump `policy_version` and regenerate fixtures via
  `scripts/regen_goldset.py`.
- `docs/antipatterns/*.yaml` — same as above.
- `tests/cassettes/*.json` — regenerated by `scripts/regen_goldset.py`. Manual edits
  break determinism.
- `.gitlab-ci.yml` — CI pipeline. Coordinate before changing; runner is self-hosted
  (`docker, teacherflow` tags) per `docs/ci-runner-setup.md`.
- `main` branch — protected. All changes via merge requests per `docs/repository-policy.md`.

## Conventions

- **Language:** comments and commit messages — English. UI strings — Russian (it's a
  product for Russian teachers). Plan / methodology docs — Russian where they already
  are, English where they already are; do not translate either way.
- **Python:** 3.12+, `ruff` for lint, type hints everywhere, `pydantic v2` for schemas.
- **Frontend:** Next.js 14 App Router + Tailwind + shadcn/ui (Day 4+).
- **Commits:** Conventional Commits (`feat:`, `fix:`, `chore:`, `docs:`, `refactor:`,
  `test:`). Scope by area: `feat(api):`, `feat(web):`, `chore(infra):`.
- **Branches:** `feat/<topic>`, `fix/<topic>`, `chore/<topic>`. One PR = one logical
  change. See `.github/PULL_REQUEST_TEMPLATE.md` for self-review checklist.
- **Secrets:** never commit `.env`. Template is `.env.example`. CI secrets live in
  GitLab CI/CD Variables, not in code.

## Backend dispatch (LLM_BACKEND env)

| Value | Used when | Network? |
|---|---|---|
| `fake` | Unit tests, smoke (`pytest -m fast`) | No |
| `recorded` | Goldset replay in CI when no live key | No |
| `gigachat` | Production hot-path, CI goldset gate, local prompt iteration | Yes (GigaChat-2 Pro/Lite) |

Default for local dev: `fake`. Default in CI: `gigachat` (with `GIGACHAT_ASYNC=1`).
Goldset gate on every PR must pass on live GigaChat — see `docs/day-0-proof-kit.md`.

## When in doubt

- Plan ambiguity → re-read `instructions-and-cases/plan.md` §-by-§; if still unclear,
  ask the orchestrator before guessing.
- Methodology question (what counts as "fail"? what threshold?) →
  `docs/difficulty-methodology.md`.
- "Where should this code live?" → plan §1.4 has the directory map. Match it.
- "Should I add this feature?" → plan §9 lists explicit cuts. If your feature is on
  that list, drop it.
