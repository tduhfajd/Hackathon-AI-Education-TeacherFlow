# Test Strategy

## 1. Цель тестирования

Тестирование должно подтвердить, что TeacherFlow:

- корректно обслуживает teacher workflow;
- генерирует и проверяет варианты в рамках методологии сложности;
- не нарушает trust/safety правила;
- стабильно работает с БД, API, экспортами и публичными ссылками;
- сохраняет возможность быстрой проверки изменений.

## 2. Объем тестирования

Входит:

- unit-тесты доменной логики;
- integration-тесты API routes;
- snapshot/export tests;
- fake/recorded LLM tests;
- live goldset и antipattern gates;
- smoke tests running stack;
- frontend lint/type-check.

Не входит в MVP:

- полноценное нагрузочное тестирование;
- pentest;
- cross-browser матрица;
- LMS integration tests.

Критические области: auth/ownership, share no answers, generation idempotency, job status, judge/voting behavior, export correctness.

## 3. Виды тестирования

| Вид | Что проверяет | Когда выполняется | Критичность |
|---|---|---|---|
| Unit | Pure logic: voting, parsing, schemas, assignment | Каждый PR | Высокая |
| Integration | API + DB behavior | Каждый PR | Высокая |
| Snapshot | PDF/DOCX payload/render regressions | При export changes | Средняя |
| Goldset | Хорошие варианты проходят | Prompt/policy changes | Критическая |
| Antipattern | Плохие варианты отклоняются | Prompt/policy changes | Критическая |
| Smoke | Running stack health | Deploy/pre-demo | Высокая |
| Frontend type/lint | UI compile health | Frontend changes | Средняя |

## 4. Ключевые сценарии

1. Регистрация -> создание task -> анализ -> генерация -> получение variant_set.
2. Повторный `POST /variant_sets` с теми же параметрами возвращает existing set/job.
3. Regenerate одного варианта не ломает остальные индексы.
4. Manual edit сохраняет HTML и пишет modification event.
5. Public share variant_card не содержит answer.
6. Assignment равномерно распределяет варианты и показывает warnings.
7. PDF/DOCX exports возвращают валидные файлы.
8. Invalid auth/ownership не дает доступ к чужим ресурсам.
9. Goldset pass-rate и antipattern reject-rate соответствуют порогам.

## 5. Нефункциональное тестирование

Производительность:

- smoke benchmark generation в fast mode;
- LLM call count tracking;
- export time sanity check.

Надежность:

- job failed path;
- SSE fallback to polling;
- readyz при недоступной БД.

Безопасность:

- JWT required for private routes;
- public share payload check;
- rate limit tests;
- upload MIME validation.

Нагрузочные сценарии: вынесены в roadmap до появления устойчивого production-трафика.

## 6. Критерии качества

Минимальные требования:

- unit и integration tests pass;
- no known P0/P1 defects;
- public share no-answer invariant покрыт тестом;
- generation job errors observable;
- goldset/antipattern thresholds выполняются для supported prompts/policies.

Недопустимые дефекты:

- утечка ответов ученикам;
- доступ к чужим private ресурсам;
- потеря вариантов без ошибки;
- silent success при failed generation;
- несовместимые API response changes без клиента.

## 7. Артефакты и результаты

- pytest отчеты;
- goldset report;
- CI logs;
- export snapshots;
- smoke output;
- documented known gaps in validation report.

## 8. Блокеры и риски тестирования

| Риск | Последствие | Митигация |
|---|---|---|
| Live LLM недоступен в CI | Нет полного quality gate | fake smoke + manual/live run before release |
| Snapshot fragility | Ложные failures | Стабильные fixtures и targeted snapshots |
| Недостаток предметных fixtures | Quality blind spots | Расширять goldset по family rollout |
| E2E browser tests отсутствуют | UI regressions могут пройти | Добавить Playwright post-MVP |

