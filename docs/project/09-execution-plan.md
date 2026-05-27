# Execution Plan

## 1. Общий подход к реализации

Стратегия реализации: поставлять TeacherFlow итеративно от минимального end-to-end сценария к расширенному classroom workflow и качественному production-ready MVP.

Основные workstreams:

- backend/API и БД;
- LLM pipeline и quality gates;
- frontend teacher workflow;
- exports/share;
- classes/assignments;
- testing/goldset/operations.

Общий порядок: сначала вертикальный slice “task -> generate -> view”, затем качество, затем выдача материалов, затем классы, затем hardening.

## 2. Фазы

| Фаза | Цель | Что входит | Критерий завершения |
|---|---|---|---|
| Phase 0 | Discovery и baseline | PDD, FS, SDD, data/API model, risks | Scope утвержден |
| Phase 1 | Core backend | Auth, tasks, DB migrations, LLM layer fake/recorded/live | API tests pass |
| Phase 2 | Generation MVP | Analyzer, generator, variant_sets, jobs, UI progress | Можно получить варианты |
| Phase 3 | Quality loop | Cheap gates, judges, voting, repair, policies | Goldset smoke passes |
| Phase 4 | Teacher workflow | TipTap edit, diff, refine, regenerate, rollback | Учитель может довести комплект |
| Phase 5 | Delivery outputs | PDF/DOCX/ZIP, public share | Раздатки готовы |
| Phase 6 | Classes | Classes, members, assignment, handouts | Ученикам назначаются варианты |
| Phase 7 | Subject rollout | ФОП-каталог, family policies, beta/strict матрица | Каталог доступен |
| Phase 8 | Production hardening | rate limits, request id, deployment, docs, smoke | MVP deployable |

## 3. Work Breakdown Structure

| ID | Рабочий пакет | Цель | Зависимости | Критерий готовности |
|---|---|---|---|---|
| WP-001 | DB schema | Создать core tables | Phase 0 | Alembic upgrade works |
| WP-002 | Auth | Регистрация и JWT | WP-001 | signup/login/me tests |
| WP-003 | Task API | CRUD и upload | WP-001/WP-002 | integration tests |
| WP-004 | LLM dispatcher | Единый fake/recorded/gigachat contract | Phase 0 | schema calls work |
| WP-005 | Analyzer | Профиль сложности | WP-004 | profile validated |
| WP-006 | Generator | N variants | WP-005 | generator output schema |
| WP-007 | Jobs | Async generation status | WP-003/WP-006 | polling/SSE works |
| WP-008 | Judges/voting | Quality decisions | WP-005/WP-006 | unit tests |
| WP-009 | Repair | Fix failed variants | WP-008 | retry budget enforced |
| WP-010 | Web task flow | UI create/analyze/generate | API ready | user can generate |
| WP-011 | Variant editor | Manual edit/refine/regenerate | WP-010 | events logged |
| WP-012 | Exports | PDF/DOCX/ZIP | WP-010 | snapshot tests |
| WP-013 | Share | Public readonly pages | WP-012 | no answers leaked |
| WP-014 | Classes | Roster and assignments | WP-010 | assignment tests |
| WP-015 | Catalog/policies | Subjects and rollout | WP-008 | catalog validation |
| WP-016 | Quality gates | goldset/antipattern CI | WP-008/WP-015 | thresholds configured |
| WP-017 | Deployment | Docker/nginx/env/smoke | all core | production smoke |

## 4. Dependency Map

Критический путь: schema -> auth/tasks -> LLM dispatcher -> analyzer/generator -> jobs -> UI generation -> quality -> exports/share.

Параллелизм:

- frontend layout can start after API contracts draft;
- exports can start once VariantSet response is stable;
- classes can start after auth and DB base;
- goldset can evolve alongside prompts and policies.

Блокирующие зависимости:

- GigaChat credentials for live mode;
- DB migrations for persistent entities;
- prompt schemas for pipeline stability.

## 5. Validation и review checkpoints

| Checkpoint | Когда | Что проверяется | Тип |
|---|---|---|---|
| CP-001 | После Phase 0 | Scope, risks, architecture | Blocking |
| CP-002 | После Phase 2 | End-to-end generation | Blocking |
| CP-003 | После Phase 3 | Quality method and goldset | Blocking |
| CP-004 | После Phase 5 | Teacher-ready outputs | Blocking |
| CP-005 | Перед deploy | Smoke, secrets, health, docs | Blocking |
| CP-006 | После deploy | Production smoke and demo flow | Blocking |

## 6. Риски реализации

| Риск | Влияние | Митигация |
|---|---|---|
| Нестабильный LLM JSON | Pipeline failures | Pydantic schemas, retries, fake/recorded |
| Задержки LLM | Poor UX | async jobs, fast mode, progress |
| Расширение предметов | Quality drift | family policies, beta labels, goldset |
| Front/backend drift | Runtime errors | shared API types and integration tests |
| Export rendering math | Broken materials | KaTeX assets, snapshots |

## 7. Допущения

- MVP разрабатывается одной небольшой командой.
- Первичный production допускает single-node Docker Compose.
- Teacher review является обязательной частью процесса.
- Live LLM gate доступен в CI при наличии ключа.

## 8. Критерии перехода к релизу

- `make test-fast`, `make test`, lint проходят.
- Smoke работает локально и на deploy.
- Goldset/antipattern gate проходит при live ключе или smoke tier явно помечен.
- Публичный share не отдает ответы.
- Экспорт PDF/DOCX корректен на типовых задачах.
- README и пользовательская справка актуальны.

