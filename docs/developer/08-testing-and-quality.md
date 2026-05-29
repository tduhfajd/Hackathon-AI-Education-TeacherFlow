# 8. Тестирование и качество

## 8.1 Пирамида тестов

```
                    ┌─────────────┐
                    │  goldset    │  live GigaChat, CI gate
                    │ antipattern │
                    └──────┬──────┘
               ┌────────────┴────────────┐
               │  integration / smoke    │
               └────────────┬────────────┘
          ┌──────────────────┴──────────────────┐
          │     unit (@pytest.mark.fast)        │
          └─────────────────────────────────────┘
```

## 8.2 Pytest

Конфиг: `pyproject.toml`, fixtures: `tests/conftest.py`.

### Маркеры

| Маркер | Назначение |
|--------|------------|
| `fast` | < 5 с суммарно; pre-commit (`make test-fast`) |
| `smoke` | HTTP против поднятого стека |
| `goldset` | Концептуально для тяжёлых сцен (основные файлы — отдельные модули) |

**Autouse:** если не `TF_ALLOW_LIVE_LLM=1`, тесты принудительно `LLM_BACKEND=fake`.

### Структура каталогов

| Путь | Содержание |
|------|------------|
| `tests/unit/` | Парсеры, voting, judges, policies, auth, orchestrator, methodical |
| `tests/integration/` | Роуты, share, classes, assignments |
| `tests/smoke/` | `test_stack.py` |
| `tests/snapshots/` | PDF export snapshots |
| `tests/goldset.py` | Gate pass-rate |
| `tests/antipattern.py` | Gate reject-rate |
| `tests/cassettes/` | JSON для `recorded` backend |

## 8.3 Goldset (methodology gate)

**Фикстуры:** `docs/goldset/<subject_dir>/*.yaml`  
**Матрица:** `docs/goldset/matrix.yaml`  
**Схема:** `docs/goldset/schema.md`

Каждая сцена: эталон + ожидаемый «хороший» вариант + метаданные предмета/класса.

**Запуск:**

```bash
make goldset          # live GigaChat, ≥80% pass
make goldset-strict   # GOLDSET_TIER=strict
make goldset-smoke    # fake + smoke tier (не блокирующий полный gate)
```

**Tiers** (env `GOLDSET_TIER`): `smoke`, `coverage`, `strict` — см. `apps/api/eval/goldset_matrix.py`.

**Порог:** ≥ **80%** сцен pass на PR при изменении промптов/политик (если в CI задан `GIGACHAT_AUTH_KEY`).

## 8.4 Antipatterns

**Фикстуры:** `docs/antipatterns/a01-*.yaml` … (9 кейсов).

Заведомо плохой вариант должен получить `repair` или `needs_review` — **reject rate ≥ 80%**.

Запуск вместе с goldset: `make goldset` → `tests/antipattern.py`.

## 8.5 Recorded cassettes

`tests/cassettes/*.json` — записи ответов LLM для детерминизма.

- **Не редактировать вручную** — ломает CI.
- Регенерация: `scripts/regen_goldset.py` (после смены методологии/промптов).

`LLM_BACKEND=recorded` для replay без сети.

## 8.6 CI (GitLab)

Файл: `.gitlab-ci.yml`

| Параметр | Значение |
|----------|----------|
| Image | `python:3.12-slim` |
| Tags | `docker`, `teacherflow` (self-hosted) |
| Job | `day0-smoke` на MR и `main` |

Шаги job:

1. `pip install -e ".[dev]"`
2. `compileall` apps/scripts
3. `eval_prompt.py` analyzer × m01
4. Goldset: если `GIGACHAT_AUTH_KEY` — live pytest goldset+antipattern; иначе `GOLDSET_TIER=smoke` + `LLM_BACKEND=fake`

## 8.7 Линт и типы

```bash
make lint    # ruff check apps scripts tests
```

Frontend: `cd apps/web && npm run lint && npm run type-check`.

## 8.8 Smoke после деплоя

```bash
make smoke
API_URL=https://api.teacherflow.ru make smoke-deploy
```

Скрипт: `scripts/smoke.py` — healthz, readyz, базовые маршруты.

## 8.9 Чеклист перед PR (генерация/LLM)

- [ ] `make test-fast`
- [ ] `make lint`
- [ ] При смене промпта: bump `version` в frontmatter
- [ ] При смене policy: bump `policy_version`
- [ ] `make goldset` локально с live ключом
- [ ] Если менялись ожидаемые ответы — `regen_goldset.py` + коммит cassettes (осознанно)

## 8.10 Отчёты

`tests/goldset_report.py` — вспомогательная отчётность по прогону (используется в tooling).

`scripts/rollout_check.py` — проверка rollout каталога предметов (`make rollout-check`).
