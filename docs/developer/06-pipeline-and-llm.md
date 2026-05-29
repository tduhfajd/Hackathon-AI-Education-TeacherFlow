# 6. Пайплайн и LLM

## 6.1 Orchestrator

**Файл:** `apps/api/pipeline/orchestrator.py`  
**Функция:** `run_pipeline()` — полный цикл; `run_single_regenerate()` — один вариант.

**Лимит repair:** `MAX_REPAIR_RETRIES = 4` на весь `variant_set` (не 4 на каждый вариант).

### Этапы (порядок)

```mermaid
flowchart TD
  A[Эталон + ответ] --> B[analyze_reference / cache]
  B --> C{template_numbers?}
  C -->|да| D[Детерминированный шаблон]
  C -->|нет| E[generate N вариантов LLM]
  D --> F[cheap_gates]
  E --> F
  F --> G{quality_mode full?}
  G -->|да| H[3 судьи + batch]
  G -->|нет| I[Пропуск судей]
  H --> J[vote_on_variant]
  I --> J
  J --> K{repair?}
  K -->|да, budget| L[generate_single / cluster repair]
  L --> H
  K -->|нет| M[PipelineResult]
```

| Этап | Модуль | Заметки |
|------|--------|---------|
| Analyze | `analyzer.py` | Профиль 5 осей; кэш в `tasks.analyzed_json` |
| Generate | `generator.py`, `template_numbers.py` | Batched N; шаблон без LLM для простой числовой математики |
| Cheap gates | `cheap_gates.py` | Детерминированные проверки до судей |
| Judges | `judge_runner.py`, `judges/*` | structural, difficulty, semantic; batch-режим |
| Profile distance | `profile_distance.py` | Может форсировать repair вне голосования |
| Voting | `voting.py` | keep / warn / repair / needs_review |
| Repair | orchestrator + `generate_single` | Хирургическая перегенерация индексов |

**Quality mode:**

- `fast` — генерация + gates, без LLM-судей (~30–60 с на демо).
- `full` — gates + 3 судьи + голосование + repair.

## 6.2 Голосование (voting)

`apps/api/pipeline/voting.py` — `vote_on_variant()`:

| Условие | Решение |
|---------|---------|
| 3/3 судей pass | `keep` |
| 2/3 pass (без hard fail structural/difficulty) | `warn` |
| structural fail | `repair` |
| 2/3 pass, но \|difficulty.delta\| > 1 | `repair` |
| ≤1 pass | `repair` |
| После исчерпания retry, ≤1 pass | `needs_review` |

**Semantic judge** — один вердикт на весь set (коллизии ответов, дубликаты); к варианту привязывается, если idx в implicated-списках.

Пороги осей и политики — в YAML + `docs/difficulty-methodology.md`.

## 6.3 LLM-слой (обязательный контракт)

**Все вызовы:**

```python
from apps.api.llm.dispatcher import get_client

client = get_client()
result = client.call(
    prompt="analyzer",           # имя файла без .md
    fixture_id="m01",            # для fake/recorded
    schema=AnalyzerOutput,       # Pydantic v2
    variables={...},
    request_id=request_id,
)
```

| Backend | Класс | Когда |
|---------|-------|-------|
| `fake` | `FakeLLMClient` | Unit-тесты, локальный dev по умолчанию |
| `recorded` | `RecordedLLMClient` | Replay `tests/cassettes/*.json` |
| `gigachat` | `GigaChatClient` | Prod, CI gate, отладка с ключом |

Диспетчер: `apps/api/llm/dispatcher.py`.  
**Запрещено:** прямой `httpx` к GigaChat вне `apps/api/llm/`.

### Роли моделей (по умолчанию)

| Роль | Модель |
|------|--------|
| Analyzer, Generator, OCR | GigaChat-2-Pro |
| Judges | GigaChat-2 (Lite) |

Переопределение — env `GIGACHAT_MODEL_*` (см. `.env.example`).

### Метрики

`apps/api/llm/metrics.py` — счётчики вызовов/токенов на прогон; orchestrator сбрасывает в начале.

## 6.4 Промпты

Каталог: `apps/api/prompts/*.md`

Frontmatter (обязателен при смысловых изменениях):

```yaml
version: "1.2.0"
last_updated: "2026-03-01"
target_subjects: ["math", "english"]
```

Основные файлы:

| Промпт | Назначение |
|--------|------------|
| `analyzer.md` | Профиль эталона |
| `generator.md` | N вариантов |
| `structural_judge.md`, `difficulty_judge.md`, `semantic_judge.md` | Судьи |
| `*_batch.md` | Батч-версии для экономии вызовов |
| `refine_variant.md` | Уточнение по запросу учителя |

**Фикстуры для fake:** `prompts/fixtures/<prompt>/<fixture_id>.json`.

**Версии в БД:** `variant_sets.prompt_versions_json` — какие версии отработали на set (отладка регрессий).

Итерация одного промпта:

```bash
make eval-prompt PROMPT=analyzer FIXTURE=m01
```

## 6.5 Политики (YAML)

| Файл | Назначение |
|------|------------|
| `policies/_base.yaml` | Общие пороги |
| `policies/math.yaml`, `english.yaml` | Демо-предметы |
| `policies/families/*.yaml` | Семейства предметов каталога |

Загрузка: `apps/api/policies/loader.py`, `resolve_policy_for_subject()`.

Поля `policy_name`, `policy_version` — в `variant_sets` при генерации.  
При изменении порогов — bump `policy_version` и прогон `make goldset`.

## 6.6 Идемпотентность и параметры

- `apps/api/pipeline/idempotency.py` — ключ из `(task_id, params_json, user_id)`.
- `generation_params.py` — нормализация параметров запроса.
- Клиент не должен слать параллельные `POST /variant_sets` с одинаковыми params — polling существующего job.

## 6.7 Отладка пайплайна

| Инструмент | Команда / путь |
|------------|----------------|
| Один промпт | `make eval-prompt` |
| Бенчмарк | `make benchmark-pipeline` |
| Полный gate | `make goldset` |
| Реген кассет | `scripts/regen_goldset.py` |
| Логи job | `generation_jobs.error_detail`, API logs + `X-Request-ID` |

При изменении `orchestrator.py` или judges — обязательно `tests/unit/test_voting.py`, `test_orchestrator*.py`, goldset при смене поведения.

## 6.8 Methodical advisor (вне пайплайна генерации)

**Не часть** `run_pipeline()` — отдельные HTTP-контуры, fail-open:

| Модуль | Промпт | Endpoint | Запись |
|--------|--------|----------|--------|
| `methodical_advisor.py` | `methodical_reference.md` | `POST /tasks/{id}/methodical-check` | `tasks.methodical_advice_json` |
| `methodical_advisor.py` | `methodical_advisor.md` | `POST /variant_sets/{id}/methodical-check` | `variant_sets.methodical_advice_json` |

Материалы для проверки: `routes/methodical.py` → `resolve_check_materials()` (auto до 5 шт. или manual IDs).

**Контракт:** не менять `params_json` / `idempotency_key` variant set; ошибки LLM → пустой advice, не 500 на hot path генерации.
