# Subject catalog rollout (ops)

Как включать 26 предметов в UI/API без путаницы с **goldset** (качество генерации).

## Три независимых рычага

| Рычаг | Env | Что делает |
|-------|-----|------------|
| Каталог | `SUBJECT_CATALOG_ENABLED=1` | API `/subjects/catalog`, классы/курсы из `catalog.yaml` |
| Продукт | `SUBJECTS_ALL_ENABLED=1` | В форме и в `POST /tasks` доступны все slug, не только math/english |
| Goldset CI | `docs/goldset/matrix.yaml` + `SUBJECTS_REPORT_ONLY_GOLDSET` | Какие пары **ломают MR**, а какие только в отчёте |

**Prod может жить с `SUBJECTS_ALL_ENABLED=1`**, пока goldset для части предметов в report-only или пока вы осознанно принимаете риск бета-качества (см. `validated_method_families` в `/config/public`).

## Рекомендуемые профили

### Демо / хакатон (все предметы видны)

```env
SUBJECT_CATALOG_ENABLED=1
SUBJECTS_ALL_ENABLED=1
SUBJECTS_REPORT_ONLY_GOLDSET=1
```

Перед показом жюри: `make rollout-check` + `make goldset-smoke` (fake) или live smoke (~13 семейств).

### Production (консервативно)

См. [deploy.md](deploy.md#subject-rollout-check-on-every-deploy):

```env
SUBJECT_CATALOG_ENABLED=1
SUBJECTS_ALL_ENABLED=0   # UI/API только math + english
SUBJECTS_REPORT_ONLY_GOLDSET=1
```

Включать `SUBJECTS_ALL_ENABLED=1` на prod только после smoke live и согласования с чеклистом goldset.

### Staging (полный каталог + измерение качества)

```env
SUBJECTS_ALL_ENABLED=1
```

Периодически: `GOLDSET_TIER=smoke` (быстро) или `make goldset` (полный gate, ~20 мин).

## Что запускать когда (не зацикливаться на full goldset)

| Цель | Команда | Сеть / время |
|------|---------|----------------|
| Pre-commit | `make test-fast` | нет, &lt;5 с |
| API + предметы | `make rollout-check` | опционально curl |
| Создание задачи 6 класс биология | `pytest tests/integration/test_tasks_routes.py -k biology -q` | fake LLM |
| Семейства методики (13) | `make goldset-smoke` + live ключ | ~5–15 мин live |
| Релиз / MR gate | `make goldset` | ~20 мин live |
| Отладка одного промпта | `make eval-prompt PROMPT=… FIXTURE=…` | Lite OK |

Полный прогон 47×3 варианта нужен **перед релизом или после смены промптов/политик**, не после каждого UI-фикса.

## Проверка после деплоя

```bash
make rollout-check API_URL=https://api.teacherflow.ru
# или вручную:
curl -s "$API_URL/config/public" | jq '{subject_catalog_enabled, subjects_all_enabled, subjects_report_only_goldset, demo_subject_slugs, validated_method_families}'
```

Ожидаемое поведение UI: не-demo предметы с `(бета)` по `method_family`, не по slug — см. trust strip и `use-public-config` fail-closed.

## Связанные документы

- [deploy.md](deploy.md) — TLS, compose, флаги на сервере
- [goldset/ROADMAP.md](goldset/ROADMAP.md) — волны фикстур и release checklist
- [goldset/QUALITY-GUARANTEE.md](goldset/QUALITY-GUARANTEE.md) — что обещаем учителю vs что гарантирует CI
- [plan-maximum-hardening-2026.md](plan-maximum-hardening-2026.md) — фазы A–E (большинство закрыты)
