# Engineering review: предметная платформа TeacherFlow 2026

Дата прогона: 2026-05-25  
Скилл: `plan-eng-review` из `/Users/vadimevgrafov/Repo-skills/gstack/plan-eng-review/SKILL.md`  
Репозиторий: `/Users/vadimevgrafov/teacherflow`  
Ветка: `feat/api-skip-mc-numbered-overlay`  
HEAD при ревью: `758c136`

Важное ограничение прогона: скилл `plan-eng-review` рассчитан на интерактивные `AskUserQuestion`-гейты по каждому найденному вопросу. В текущей среде такого инструмента нет, поэтому я не останавливал прогон на каждом решении, а зафиксировал инженерные рекомендации и нерешенные решения прямо в этом документе. Это адаптированный прогон, но с сохранением структуры скилла: scope challenge, архитектура, качество кода, тесты, производительность, failure modes, parallelization, implementation tasks, review report.

## Executive summary

Проект уже существенно продвинут дальше исходного состояния "английский и математика". В текущем `main` есть предметный каталог РФ 2026, API `/subjects/catalog`, публичные feature flags, расширенная схема `AnalyzerOutput`, предметные policy fallback'и, UI выбора класса/предмета/курса, goldset matrix по method family, observability и smoke fixtures.

Главный инженерный вывод: задача уже не "добавить все предметы", а "закрыть production-готовность rollout-модели". Сейчас каталог и UI умеют показывать все предметы, но runtime-гейты не полностью согласованы. Самый серьезный риск: когда `SUBJECTS_ALL_ENABLED=0`, API каталога скрывает недемо-предметы, но прямой запрос создания задания все равно может пройти для любого предмета из каталога. Второй риск: веб-клиент при недоступности `/config/public` включает локальный default "все предметы доступны", то есть fail-open вместо fail-closed.

Рекомендация: не переписывать предметную платформу. Сделать короткий hardening-проход: синхронизировать rollout gate на API и UI, добавить регрессионные тесты, обновить устаревший goldset schema doc, зафиксировать production-профили feature flags, после этого считать платформу готовой к широкой предметной доработке и наполнению eval fixtures.

## Step 0: Scope Challenge

### Что уже частично или полностью решает задачу

| Подзадача | Уже есть | Вывод |
|---|---|---|
| Канонический список предметов РФ 2026 | `apps/api/subjects/catalog.yaml` с `catalog_version: 2026.1`, классами, статусами, курсами, method families | Переиспользовать, не создавать второй справочник |
| Отдача предметов в UI | `apps/api/routes/subjects.py` возвращает `/subjects/catalog`, поддерживает `grade` | Переиспользовать, но синхронизировать rollout gate |
| Валидация subject/grade/course | `apps/api/subjects/validation.py` нормализует subject и проверяет grade/course | Доработать gate `subjects_all_enabled`, не дублировать |
| UI выбора предмета | `apps/web/components/tasks/task-create-form.tsx` грузит каталог, фильтрует по классу, показывает курсы | Переиспользовать, затем вынести часть логики в hook/component |
| Политики генерации | `apps/api/policies/loader.py` ищет policy по `subjects/{slug}__{course}`, `subjects/{slug}`, legacy, family, `_base` | Хорошая слоистая модель, развивать по method family |
| Analyzer schema | `apps/api/pipeline/schemas.py` перешел на open-ended `subject: str`, `method_family`, `grade_level`, `course_slug`, `subject_traits` | Правильная основа для предметов вне math/english |
| Goldset expansion | `apps/api/eval/goldset_matrix.py`, `docs/goldset/matrix.yaml`, `tests/goldset.py` поддерживают tiers и report-only | Хорошая основа, но docs и gating нужно обновить |
| Observability rollout | Коммиты `feat: phase 8 subject rollout flags and observability` и связанные тесты | Проверить метрики через тесты и runbook |

### Минимальный набор изменений до цели

Цель "работать со всеми школьными предметами РФ 2026 с 1 по 11 классы" не требует нового сервиса, новой базы или отдельной предметной модели. Минимальный инженерный план:

1. Сделать rollout gate единым: если `SUBJECTS_ALL_ENABLED=0`, недемо-предметы запрещены не только в каталоге, но и в `POST /tasks`, upload routes и любом server-side task creation path.
2. Сделать веб-конфигурацию fail-closed: если `/config/public` не загрузился, UI не должен сам включать все предметы.
3. Добавить регрессионные тесты на прямой API bypass и frontend config fallback.
4. Обновить goldset schema doc и README-подсказки под multi-subject reality.
5. Зафиксировать production feature flag posture: dev/demo может быть all-on, production должен быть явно задан через env или deploy config.
6. Продолжать расширение quality gates по method families, а не ждать полного goldset покрытия по каждому предмету.

### Complexity check

Фактическая реализация уже затрагивает больше 8 файлов и несколько подсистем: API routes, subjects loader, validation, rollout, policies, pipeline schemas, job runner, orchestrator, web form, API client, eval matrix, docs, tests. По правилам `plan-eng-review` это complexity smell и должен был быть интерактивный стоп-гейт.

Адаптированная рекомендация без интерактива: scope не снижать до "только math/english", потому что большая часть платформенной работы уже сделана и коммиты в `main` показывают выбранное направление. Снизить нужно не продуктовый охват, а следующий diff: один hardening PR вместо продолжения фич. Это дает максимальную ценность с минимальным риском.

### Search check

Новые инфраструктурные паттерны не вводятся. Решение опирается на существующие boring tools: FastAPI routes, Pydantic settings, YAML catalog, React client state, pytest. Это [Layer 1]: встроенные и уже используемые механизмы проекта.

### TODO cross-reference

`TODOS.md` в репозитории не найден. Потенциальные TODO ниже оформлены как backlog-кандидаты в разделе "TODO suggestions", но я не создавал отдельный `TODOS.md`, потому что пользователь просил отдельный файл с планом, а не изменение backlog.

### Completeness check

Текущая реализация близка к complete lake по платформе, но пока shortcut по rollout safety. С AI-assisted разработкой дешевле закрыть все API/UI/error-path tests сейчас, чем ловить рассинхрон feature flags после запуска.

### Distribution check

Новый artifact type не вводится. Это web/API изменение внутри существующего продукта. Отдельная build/publish pipeline не нужна.

## Architecture Review

### 1. [P1] (confidence: 9/10) `apps/api/subjects/validation.py:31` — `SUBJECTS_ALL_ENABLED=0` не блокирует прямое создание задания с недемо-предметом

Мотивирующие строки:

- `apps/api/subjects/rollout.py:23-27`: `filter_subjects_for_rollout` скрывает недемо-предметы, когда all-subjects rollout выключен.
- `apps/api/routes/subjects.py:36`: каталог применяет `filter_subjects_for_rollout(subjects)`.
- `apps/api/subjects/validation.py:31-50`: когда catalog включен, `resolve_task_subject_fields` проверяет только наличие предмета и grade/course, но не проверяет `subjects_all_enabled()`.

Почему это важно: UI может показывать только `math`/`english`, но прямой API-запрос с `subject=dnkr` или `subject=physics` пройдет, если предмет есть в каталоге и grade/course валидны. Это нарушает смысл rollout flag как safety gate.

Рекомендация: в `resolve_task_subject_fields` после `entry = get_subject(subject)` добавить server-side gate:

- если `subjects_all_enabled()` false и `canonical` не в `DEMO_SUBJECT_SLUGS`, вернуть HTTP 422 с тем же русским сообщением "Выберите предмет из списка";
- оставить `SUBJECT_CATALOG_ENABLED=0` legacy path как есть;
- добавить тест `test_resolve_task_rejects_non_demo_when_all_subjects_disabled`;
- добавить route-level regression на `POST /tasks` или ближайший unit/integration path, который реально проходит через `resolve_task_subject_fields`.

Tradeoff: это небольшое дублирование логики с catalog route, но оно правильно размещено у trust boundary. UI никогда не должен быть единственным gate.

### 2. [P1] (confidence: 9/10) `apps/web/lib/use-public-config.ts:7` — веб-клиент fail-open включает все предметы при сбое `/config/public`

Мотивирующие строки:

- `apps/web/lib/use-public-config.ts:7-10`: `DEFAULT_CONFIG` задает `subject_catalog_enabled: true`, `subjects_all_enabled: true`.
- `apps/web/lib/use-public-config.ts:24-25`: `.catch(() => { if (!cancelled) setData(DEFAULT_CONFIG); })`.
- `apps/api/routes/config_public.py:22-28`: backend уже отдает публичные flags, то есть frontend должен доверять server config, а не включать широкий rollout локально.

Почему это важно: если API config route временно недоступен, пользователь увидит UI всех предметов, хотя production мог намеренно держать rollout выключенным. Потом submit может падать на backend или, из-за issue 1, проходить. Оба варианта плохие: либо ложная affordance, либо обход rollout.

Рекомендация: сделать fallback fail-closed:

```ts
const DEFAULT_CONFIG: PublicConfig = {
  subject_catalog_enabled: false,
  subjects_all_enabled: false,
  demo_subject_slugs: ["english", "math"],
};
```

Или лучше: вернуть `{ config, loading, error }` из hook и в форме показывать recoverable error с retry, не подменяя конфиг. Минимальный diff: fail-closed default + тест на hook/UI helper.

### 3. [P2] (confidence: 8/10) `apps/api/config.py:85` — production posture feature flags сейчас all-on по умолчанию

Мотивирующие строки:

- `apps/api/config.py:85-95`: `subject_catalog_enabled`, `subjects_all_enabled`, `subjects_report_only_goldset` имеют `default=True`.
- `apps/api/config.py:89-91`: описание `subjects_all_enabled`: "When false, API/UI only offer demo subjects".

Почему это важно: default `True` удобен для разработки и демо, но опасен как production default. Если env не задан в новом окружении, продукт сразу включает полный предметный каталог.

Рекомендация: если команда действительно готова к all-subjects-by-default, оставить default `True`, но добавить deployment checklist и smoke test, который явно печатает effective flags. Если нужен controlled rollout, поменять `subjects_all_enabled` default на `False` и включать all subjects только env-переменной в целевых окружениях.

Мой выбор: для production reliability лучше default false, env explicit true для staging/demo/prod после готовности. Для локальной разработки можно включать через `.env.example` или dev compose.

### Architecture data flow

```text
Teacher opens create form
        |
        v
GET /config/public -------------- failure today ------------+
        |                                                   |
        v                                                   v
public flags                                   web DEFAULT_CONFIG (currently all-on)
        |
        v
GET /subjects/catalog?grade=N
        |
        +--> subject_catalog_enabled?
        |       false -> 503
        |
        +--> filter_subjects_for_rollout()
                |
                +--> SUBJECTS_ALL_ENABLED=true  -> all catalog subjects
                +--> SUBJECTS_ALL_ENABLED=false -> math, english only

Teacher submits task
        |
        v
POST /tasks or upload route
        |
        v
resolve_task_subject_fields()
        |
        +--> SUBJECT_CATALOG_ENABLED=false -> demo-only gate exists
        |
        +--> SUBJECT_CATALOG_ENABLED=true
                |
                +--> get_subject(subject)
                +--> validate grade/course
                +--> MISSING: SUBJECTS_ALL_ENABLED demo-only gate
```

## Code Quality Review

### 4. [P2] (confidence: 8/10) `apps/web/components/tasks/task-create-form.tsx:103` — create form теперь смешивает загрузку конфигурации, каталог, фильтрацию, выбор курса и submit

Мотивирующие строки:

- `apps/web/components/tasks/task-create-form.tsx:103-151`: компонент сам грузит public config и catalog, управляет loading/error.
- `apps/web/components/tasks/task-create-form.tsx:153-181`: компонент сам применяет rollout filtering и course selection.
- `apps/web/components/tasks/task-create-form.tsx:192-237`: тот же компонент делает submit/upload и error mapping.
- `apps/web/components/tasks/task-create-form.tsx:239-248`: validation state зависит от config, catalog, search, course и input mode.

Почему это важно: компонент уже не просто форма. Он стал orchestration layer. Следующая предметная доработка, например зависимые elective/profile группы, native language уточнение или school-specific availability, будет добавлять state и effects в уже перегруженное место.

Рекомендация: не переписывать сейчас UI целиком. После P1 rollout fixes вынести минимум:

- `useSubjectCatalogSelection({ gradeLevel, config })` для загрузки каталога, rollout subjects, filtered subjects, selected subject, course options;
- `SubjectPicker` для поиска, группировки, hints и course select;
- оставить submit в `TaskCreateForm`, потому что он близок к форме.

Это P2 same-branch cleanup, если UI еще будет активно развиваться. Если нужен самый короткий hardening PR, можно отложить в TODO.

### 5. [P2] (confidence: 10/10) `docs/goldset/schema.md:3` — goldset документация осталась math/english-only

Мотивирующие строки:

- `docs/goldset/schema.md:3`: "every file under `docs/goldset/{math,english}/*.yaml`".
- `docs/goldset/schema.md:10`: `subject` описан как enum `math | english`.
- `docs/goldset/schema.md:72`: parent directory validation только `math/` или `english/`.
- `tests/unit/test_goldset_matrix.py:77-82`: тест уже проверяет `russian_language` fixtures.
- `apps/api/eval/goldset_matrix.py:77`: discovery реально ходит по `docs/goldset/<subject-dir>/*.yaml` для всех директорий.

Почему это важно: документация теперь активно вводит в заблуждение того, кто будет добавлять fixtures по новым предметам. Это повышает шанс неправильного YAML и false confidence в eval покрытии.

Рекомендация: обновить `docs/goldset/schema.md` в том же hardening-проходе. Новая модель: `subject` является catalog slug, parent directory должен совпадать с subject slug или разрешенным legacy alias, subject-specific axes для math/english остаются, остальные предметы используют common axes + `subject_traits`/method-family guidance.

## Test Review

### Test framework detection

Проект использует Python + pytest для backend/unit/integration/smoke тестов и Next.js frontend с lint. Обнаружены:

- `pyproject.toml`, `pytest.ini`, `tests/`
- `Makefile`: `test`, `test-fast`, `goldset`, `goldset-smoke`, `lint`
- `apps/web/package.json`: `lint`
- Предметные тесты: `tests/unit/test_subject_catalog.py`, `tests/unit/test_subject_rollout.py`, `tests/unit/test_subjects_api.py`, `tests/unit/test_subject_catalog_ui.py`, `tests/unit/test_policies_loader.py`, `tests/unit/test_generator_subject_pack.py`, `tests/unit/test_goldset_matrix.py`, `tests/unit/test_subject_metrics.py`, `tests/goldset.py`

### Coverage diagram

```text
CODE PATHS                                               USER FLOWS
[+] apps/api/routes/config_public.py                     [+] Teacher opens create form
  ├── [★★ TESTED?] returns current settings                ├── [★★ TESTED] catalog loads for grade
  └── [GAP] config route unavailable                       ├── [GAP] [→E2E] config unavailable -> fail-closed UX
                                                            └── [GAP] stale tab after flag changes

[+] apps/api/routes/subjects.py                          [+] Teacher filters subjects by grade
  ├── [★★★ TESTED] all subjects returned                   ├── [★★ TESTED] biology in grade 6, physics not
  ├── [★★ TESTED] grade filter                             └── [GAP] rollout off -> catalog and submit agree
  └── [★★ TESTED] rollout filter demo-only

[+] apps/api/subjects/validation.py                      [+] Direct API task creation
  ├── [★★ TESTED] catalog disabled -> math accepted         ├── [GAP] [REGRESSION] non-demo rejected when all off
  ├── [★★ TESTED] grade/course validation via catalog       └── [GAP] invalid course message is stable
  └── [GAP] SUBJECTS_ALL_ENABLED=false server-side gate

[+] apps/web/components/tasks/task-create-form.tsx        [+] Teacher selects subject/course
  ├── [★★ TESTED] helper-level catalog UI logic             ├── [GAP] [→E2E] course required for algebra/geometry
  ├── [GAP] hook/config failure behavior                    ├── [GAP] no subjects for search/grade recovery
  └── [GAP] rapid grade changes while catalog requests race └── [GAP] upload route carries grade/course

[+] apps/api/eval/goldset_matrix.py                      [+] Maintainer runs goldset tiers
  ├── [★★★ TESTED] smoke one per method family              ├── [★★ TESTED] coverage blocks math/english only
  ├── [★★ TESTED] russian_language discovered               └── [GAP] strict/all used before release
  └── [GAP] docs schema aligned with matrix reality

COVERAGE ESTIMATE: 15/27 paths tested (56%)
QUALITY: ★★★:3  ★★:12  ★:0
GAPS: 12 total, including 2 E2E-worthy and 1 regression-level API gate
```

### Missing test requirements

1. **CRITICAL regression unit test**: `tests/unit/test_subject_rollout.py`
   - Set `SUBJECT_CATALOG_ENABLED=1`, `SUBJECTS_ALL_ENABLED=0`.
   - Call `resolve_task_subject_fields("physics", 7, None)`.
   - Assert HTTP 422.
   - Also assert `math` and `english` still pass.

2. **Route-level regression test**: closest existing task route test, likely `tests/integration/test_tasks_routes.py` or `tests/unit/test_subjects_api.py` if a lighter route fixture exists.
   - With rollout off, direct create/upload payload with `subject=physics` must fail before pipeline/generation.
   - This proves the trust boundary is backend, not UI.

3. **Frontend fail-closed test**: `tests/unit/test_subject_catalog_ui.py` or a web test location if JS tests exist.
   - Verify public config fallback does not expose all subjects.
   - If no JS test runner exists, move `DEFAULT_CONFIG` into a pure helper and test at helper level, or add a small Vitest setup as a separate frontend test task.

4. **Course validation test**: API route should reject `math` grade 7 without required `course_slug` if catalog says a course is needed, and reject an invalid course slug with a stable Russian error.

5. **Goldset documentation test or lint check**:
   - Minimum: update docs manually.
   - Better: add a lightweight docs assertion that schema docs do not contain `math|english` as the only subject enum.

6. **Release eval gate**:
   - Before declaring "all subjects enabled", run `make goldset-smoke` for method families and `GOLDSET_TIER=strict` at least once in CI or release checklist.
   - If `SUBJECTS_REPORT_ONLY_GOLDSET=1`, release notes must state which subject dirs are report-only.

## Performance Review

### 6. [P2] (confidence: 7/10) `apps/api/policies/loader.py:120` — policy documents are loaded from disk repeatedly on hot paths

Мотивирующие строки:

- `apps/api/policies/loader.py:110-117`: `_load_yaml_raw` reads YAML from disk each call.
- `apps/api/policies/loader.py:120-153`: `load_policy_document` does merge/validation but has no cache.
- `apps/api/policies/loader.py:185-198`: `resolve_policy_for_subject` calls `load_policy_document(stem)`.

Почему это важно: при массовой генерации вариантов на новых предметах policy lookup может оказаться в hot path. YAML I/O само по себе небольшое, но оно будет повторяться для одинаковых subject/family policies.

Рекомендация: добавить `@lru_cache(maxsize=128)` на `load_policy_document(stem)` или внутренний cached wrapper без `_stack`, плюс тест `cache_clear` для тестовой изоляции. Это не P1, потому что текущий масштаб, вероятно, выдержит, но это дешевое снижение latency variance.

## Failure Modes

| Codepath | Реалистичный сбой | Тест есть | Error handling есть | Что видит пользователь | Severity |
|---|---|---:|---:|---|---|
| `resolve_task_subject_fields` при rollout off | Direct API создает задание с `physics`, хотя UI скрывает предмет | Нет | Нет | Задание создается вне rollout | Critical gap |
| `usePublicConfig` config fetch | `/config/public` 500/timeout, frontend включает all subjects | Нет | Частично, но fail-open | Видит недоступные предметы или получает submit error | P1 |
| `/subjects/catalog` | Catalog disabled returns 503 | Частично | Да | UI показывает "Не удалось загрузить список предметов" | P2 |
| Course selection | Grade changes while prior request resolves later | Не найден | Cancel flag есть | Может мигнуть/сменить предмет | P3 |
| Policy resolution | Missing subject-specific policy falls to family/base | Есть unit tests для loader | Да, fallback intentional | Качество генерации менее предметное | P2 |
| Goldset report-only | Новый предмет падает, но CI green из-за report-only | Частично | Да, intentional | Пользователь не видит, команда может пропустить quality drift | P2 |
| Docs schema | Maintainer добавляет fixture по старой math/english схеме | Нет | Нет | Ошибка в CI или ложное покрытие | P2 |

Критический gap: 1.

## NOT in scope

- Полная ручная методическая политика для каждого предмета и каждого класса: слишком большой объем, лучше развивать по method family и точечно усиливать high-traffic subjects.
- Полное blocking goldset покрытие всех предметов перед включением UI: это задержит запуск, а report-only + smoke family gate дает управляемый rollout.
- Новая БД-модель school-specific curriculum: полезно позже для региональных/школьных вариаций, но сейчас каталог YAML быстрее и достаточно прозрачен.
- Переписывание `TaskCreateForm` целиком: сначала закрыть P1 gate, затем делать UI extraction.
- Автоматическое подтягивание актуальных приказов Минпросвещения из внешних источников: для версии `2026.1` лучше явный catalog file с provenance и ручным review.
- Перевод всего frontend test stack на E2E прямо сейчас: нужен хотя бы один E2E smoke для create flow, но полный E2E suite можно планировать отдельно.

## What already exists

- `apps/api/subjects/catalog.yaml`: главный source of truth для предметов и классов.
- `apps/api/subjects/loader.py`: загрузка и alias/grade/course validation.
- `apps/api/subjects/rollout.py`: feature flags и demo-only filter.
- `apps/api/subjects/validation.py`: trust boundary для task subject fields, но требует gate fix.
- `apps/api/routes/subjects.py`: публичный catalog endpoint с rollout filter.
- `apps/api/routes/config_public.py`: публичные flags для UI.
- `apps/api/policies/loader.py`: многоуровневый policy fallback.
- `apps/api/pipeline/schemas.py`: open-ended subject + method family поля.
- `apps/web/components/tasks/task-create-form.tsx`: UI для grade/subject/course selection.
- `apps/web/lib/subject-catalog-ui.ts`: helper logic для группировки и фильтрации.
- `apps/api/eval/goldset_matrix.py`: discovery и tiering goldset по всем subject dirs.
- `tests/unit/test_*subject*`, `tests/unit/test_goldset_matrix.py`, `tests/goldset.py`: хорошая база тестов, но без P1 regression.

## TODO suggestions

Эти TODO не были записаны в `TODOS.md`, потому что интерактивный gate недоступен. Рекомендую добавить после подтверждения.

1. **What:** Ввести production rollout checklist для subject flags.  
   **Why:** Чтобы новое окружение не включало полный каталог случайно.  
   **Pros:** Меньше риска при деплое.  
   **Cons:** Небольшая операционная дисциплина и обновление docs.  
   **Context:** `subject_catalog_enabled`, `subjects_all_enabled`, `subjects_report_only_goldset` сейчас default true.

2. **What:** Добавить один browser/E2E smoke на создание задания с классом, предметом и курсом.  
   **Why:** Unit tests не ловят рассинхрон web config/catalog/submit.  
   **Pros:** Поймает самые дорогие UX regression.  
   **Cons:** Потребуется стабильный frontend test setup.  
   **Context:** `TaskCreateForm` связывает несколько async/state paths.

3. **What:** Постепенно выносить subject-specific policies из `_base` в method-family docs.  
   **Why:** Все предметы будут работать технически, но качество генерации зависит от методической настройки.  
   **Pros:** Улучшение качества без раздувания политики на каждый предмет.  
   **Cons:** Нужен eval-driven контент-процесс.  
   **Context:** `resolve_policy_stem` уже поддерживает `families/{method_family}`.

## Worktree parallelization strategy

| Step | Modules touched | Depends on |
|---|---|---|
| A. API rollout hard gate | `apps/api/subjects`, `apps/api/routes`, `tests/` | — |
| B. Web config fail-closed | `apps/web/lib`, `apps/web/components`, frontend tests | — |
| C. Goldset docs/schema update | `docs/goldset`, possibly `tests/` docs lint | — |
| D. Policy loader cache | `apps/api/policies`, `tests/unit` | — |
| E. Release/runbook flags | docs/config/deploy files | A, B |

Parallel lanes:

- Lane A: API rollout hard gate -> route regression tests.
- Lane B: Web config fail-closed -> UI/helper tests.
- Lane C: Goldset docs/schema update.
- Lane D: Policy loader cache.
- Lane E: Release checklist after A+B.

Execution order: launch A + B + C in parallel worktrees. D can run in parallel if someone owns tests. Merge A+B before E. Avoid merging B before A in production, because frontend fail-closed helps but backend trust boundary is the real safety line.

Conflict flags: A and D both touch backend tests but different modules. A and B both may touch shared API contract docs. Low merge risk.

## Implementation Tasks

Synthesized from this review's findings. Each task derives from a specific finding above. Run with Claude Code or Codex; checkbox as you ship.

- [ ] **T1 (P1, human: ~2h / CC: ~15min)** — API subjects — Enforce `SUBJECTS_ALL_ENABLED` inside task subject validation.
  - Surfaced by: Architecture Review issue 1 — direct API can bypass demo-only rollout.
  - Files: `apps/api/subjects/validation.py`, `tests/unit/test_subject_rollout.py`, route/integration task test.
  - Verify: `pytest tests/unit/test_subject_rollout.py tests/integration/test_tasks_routes.py -q`.

- [ ] **T2 (P1, human: ~1h / CC: ~10min)** — Web config — Make public config fallback fail-closed.
  - Surfaced by: Architecture Review issue 2 — `/config/public` failure exposes all subjects in UI.
  - Files: `apps/web/lib/use-public-config.ts`, frontend helper/test location.
  - Verify: frontend unit test or `npm run lint` plus manual config-failure check.

- [ ] **T3 (P2, human: ~1h / CC: ~10min)** — Config/deploy — Decide explicit production default for all-subject rollout.
  - Surfaced by: Architecture Review issue 3 — `subjects_all_enabled` default true.
  - Files: `apps/api/config.py`, `.env.example`, deployment docs/runbook.
  - Verify: settings test or startup smoke output confirms intended flags.

- [ ] **T4 (P2, human: ~2h / CC: ~20min)** — Web form — Extract subject catalog selection from `TaskCreateForm`.
  - Surfaced by: Code Quality Review issue 4 — form mixes config, catalog, filtering, course and submit.
  - Files: `apps/web/components/tasks/task-create-form.tsx`, new hook/component under `apps/web/lib` or `apps/web/components/tasks`.
  - Verify: existing UI behavior unchanged; lint passes; helper tests cover grade/search/course.

- [ ] **T5 (P2, human: ~45min / CC: ~8min)** — Goldset docs — Update schema docs to multi-subject catalog reality.
  - Surfaced by: Code Quality Review issue 5 — docs still say `math|english` only.
  - Files: `docs/goldset/schema.md`, optional README references.
  - Verify: `rg "math,english|math\\|english|\\{math,english\\}" docs/goldset README.md`.

- [ ] **T6 (P2, human: ~1h / CC: ~10min)** — Policies — Cache loaded policy documents.
  - Surfaced by: Performance Review issue 6 — repeated YAML reads and validation.
  - Files: `apps/api/policies/loader.py`, `tests/unit/test_policies_loader.py`.
  - Verify: policy loader tests pass and cache clear behavior works in tests.

- [ ] **T7 (P2, human: ~2h / CC: ~20min)** — Eval/release — Add release checklist for `goldset-smoke`, strict tier, and report-only subjects.
  - Surfaced by: Test Review — report-only goldsets can hide quality drift.
  - Files: release docs, Makefile comments or CI workflow if available.
  - Verify: `make goldset-smoke`; optional `GOLDSET_TIER=strict pytest tests/goldset.py`.

## Test Plan Artifact

This is the QA-consumable test plan content for this eng review.

Affected pages/routes:

- `GET /config/public` — verify public feature flags are reflected in UI and failure does not enable all subjects.
- `GET /subjects/catalog?grade=N` — verify grade filtering and rollout filtering agree.
- `POST /tasks` and upload task creation — verify direct API rejects non-demo subjects when `SUBJECTS_ALL_ENABLED=0`.
- Task create page — verify class, subject, course and input mode produce the expected payload.
- Goldset commands — verify smoke covers method families and strict/all tiers are available for release checks.

Key interactions:

- Teacher changes grade, searches subject, selects course when required, creates task.
- Teacher sees a recoverable error if subject catalog/config cannot load.
- Maintainer runs smoke goldset before enabling all subjects broadly.

Edge cases:

- `SUBJECT_CATALOG_ENABLED=0`.
- `SUBJECTS_ALL_ENABLED=0` with direct API non-demo subject.
- `/config/public` timeout/500.
- Invalid course slug for a valid subject/grade.
- Empty subject search result.
- Report-only goldset failure.

Critical paths:

- Create math/english task when rollout is demo-only.
- Reject non-demo task when rollout is demo-only.
- Create non-demo task when all-subject rollout is explicitly enabled.
- Run `make goldset-smoke` across method families.

## Review Readiness Dashboard

```text
+====================================================================+
|                    REVIEW READINESS DASHBOARD                       |
+====================================================================+
| Review          | Runs | Last Run            | Status    | Required |
|-----------------|------|---------------------|-----------|----------|
| Eng Review      |  1   | 2026-05-25          | ISSUES    | YES      |
| CEO Review      |  1   | 2026-05-25          | ISSUES    | no       |
| Design Review   |  0   | —                   | —         | no       |
| Adversarial     |  0   | —                   | —         | no       |
| Outside Voice   |  0   | —                   | —         | no       |
+--------------------------------------------------------------------+
| VERDICT: NOT CLEARED — P1 rollout issues should be fixed first      |
+====================================================================+
```

## Completion Summary

- Step 0: Scope Challenge — scope accepted as platform direction, next diff reduced to hardening.
- Architecture Review: 3 issues found.
- Code Quality Review: 2 issues found.
- Test Review: diagram produced, 12 gaps identified.
- Performance Review: 1 issue found.
- NOT in scope: written.
- What already exists: written.
- TODOS.md updates: 3 items proposed, not applied due unavailable interactive gate.
- Failure modes: 1 critical gap flagged.
- Outside voice: skipped because the skill's interactive confirmation gate is unavailable.
- Parallelization: 5 lanes, 4 can start parallel, 1 waits for API/UI hardening.
- Lake Score: 6/7 recommendations choose complete option; one UI extraction can be deferred.

## Unresolved decisions that may bite later

1. Should `subjects_all_enabled` default to false in production code, or stay true with deploy-time explicit configuration?
2. Should frontend get a real JS/Vitest test harness now, or should fail-closed behavior be covered indirectly through helper extraction/manual QA?
3. Should all non-demo subjects remain report-only in goldset, or should the release gate progressively make high-traffic subjects blocking?
4. Should `TaskCreateForm` extraction happen in the hardening PR or immediately after P1 fixes?
5. Should `TODOS.md` be created for the deferred work, or should these stay in this plan file until implementation starts?

## GSTACK REVIEW REPORT

| Review | Trigger | Why | Runs | Status | Findings |
|--------|---------|-----|------|--------|----------|
| CEO Review | `/plan-ceo-review` | Scope & strategy | 1 | issues_open | mode: `SELECTIVE_EXPANSION_ADAPTED`, 1 critical gap |
| Codex Review | `/codex review` | Independent 2nd opinion | 0 | — | Not run |
| Eng Review | `/plan-eng-review` | Architecture & tests (required) | 1 | issues_open | 11 issues/gaps, 1 critical gap |
| Design Review | `/plan-design-review` | UI/UX gaps | 0 | — | Not run |
| DX Review | `/plan-devex-review` | Developer experience gaps | 0 | — | Not run |

**UNRESOLVED:** 5 decisions remain because the interactive `AskUserQuestion` gate is unavailable in this environment.  
**VERDICT:** ENG NOT CLEARED — fix P1 rollout gate and fail-closed UI config before treating the all-subject platform as production-ready.
