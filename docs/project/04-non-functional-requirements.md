# Non-Functional Requirements

## 1. Область документа

Документ задает качественные требования к MVP TeacherFlow: производительность, масштабируемость, надежность, безопасность, наблюдаемость, поддерживаемость, UX-качество и compliance-границы.

## 2. Производительность

| Требование | Метрика | Целевое значение / диапазон | Контекст |
|---|---|---|---|
| Fast generation должна быть пригодна для демонстрации | Wall-clock на N=3-7 | Ориентир 30-60 секунд при GigaChat 1 поток | Demo/prod MVP |
| Happy-path должен минимизировать LLM-вызовы | LLM calls | Ориентир 3-8 calls вместо N x judges | Pipeline |
| API CRUD должен быть интерактивным | HTTP latency | Без LLM-зависимости в обычных CRUD | UI |
| Polling не должен перегружать API | Poll interval | 2 секунды на job polling | Generation UI |
| Экспорт должен завершаться в рамках обычного UX-ожидания | Время ответа | Секунды для типового комплекта | Export |

## 3. Масштабируемость

Ожидаемый рост MVP: одиночный сервер, один API worker, один LLM concurrency slot, PostgreSQL и web container.

Горизонт масштабирования:

- увеличить `LLM_CONCURRENCY` при доступном тарифе;
- вынести jobs в отдельный worker;
- заменить in-process rate limit на shared storage;
- добавить Redis/queue только после подтверждения нагрузки.

Ограничения: при нескольких API replicas in-process counters и background task registry перестают быть глобальными.

## 4. Надежность и доступность

- Health endpoint `/healthz` должен подтверждать живость приложения.
- Readiness endpoint `/readyz` должен проверять доступность PostgreSQL.
- Длинная генерация должна сохранять job state и error details.
- Shutdown должен дать in-flight jobs короткое окно на завершение и затем отменить зависшие задачи.
- При сбое LLM пользователь должен получить понятную ошибку, а не бесконечный loader.

## 5. Безопасность

Контроль доступа:

- защищенные API требуют JWT;
- пользователь может читать и менять только свои tasks/classes/variant_sets;
- public share endpoints не требуют auth, но отдают только разрешенный readonly payload.

Защита данных:

- пароли хранятся только как bcrypt hash;
- секреты находятся в `.env`, не в репозитории;
- media uploads ограничены разрешенными image MIME;
- публичные variant_card links не включают ответы.

Аудит:

- modification_events фиксируют генерацию, правки, перегенерацию, удаление и экспорт;
- generation_jobs фиксируют ошибки и LLM metrics.

Чувствительные зоны:

- пользовательские задания и списки учеников;
- ответы к заданиям;
- GigaChat credentials;
- JWT secret.

## 6. Наблюдаемость

Логи: backend должен прокидывать request id и писать ошибки jobs.

Метрики:

- LLM calls total/skipped;
- LLM tokens total;
- LLM wallclock;
- subject metrics: generations ok/partial/failed, repair, disagreements, manual edits;
- stats summary: tasks, variant sets, exports, average keep rate.

Алерты: для MVP формальные алерты не обязательны; production roadmap должен добавить monitoring по readyz, job failure rate и LLM latency.

## 7. Поддерживаемость

- Все LLM-вызовы проходят через `apps.api.llm`.
- Prompts versioned in frontmatter.
- Policies versioned and loaded from YAML.
- DB schema managed by Alembic.
- Frontend API types должны обновляться вместе с backend response schemas.
- Tests должны покрывать unit/integration/goldset/antipattern flows.

## 8. Юзабилити и UX-качество

- Пользователь должен понимать текущий шаг генерации.
- Fast/full mode должен быть объяснен через поведение UI, а не скрыт.
- Ошибки должны быть actionable.
- Rich-text редактор должен позволять учителю исправить AI-результат без выхода из workflow.
- Публичные страницы для учеников должны быть простыми и не раскрывать teacher-only данные.

## 9. Compliance / регуляторика

MVP должен минимизировать хранение персональных данных: ученик представлен display name в рамках класса учителя. До публичного масштабирования требуется уточнить privacy policy, сроки хранения данных, порядок удаления аккаунта и материалов.

## 10. Риски и пробелы

| Риск / gap | Влияние | Требуемое уточнение |
|---|---|---|
| Нет формального SLA | Нельзя обещать enterprise-доступность | Определить после MVP |
| In-process rate limit | Некорректен при нескольких replicas | Вынести в shared storage |
| JWT localStorage | XSS-sensitive | Рассмотреть httpOnly cookies |
| Нет full DPA/privacy документа | Ограничивает публичную эксплуатацию | Подготовить legal docs |

