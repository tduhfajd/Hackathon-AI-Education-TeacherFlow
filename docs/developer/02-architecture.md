# 2. Архитектура

## 2.1 Логическая схема

```mermaid
flowchart LR
  subgraph browser [Браузер учителя]
    Web[Next.js apps/web]
  end
  subgraph docker [Docker Compose]
    Nginx[nginx dev :8080]
    API[FastAPI apps/api]
    PG[(PostgreSQL)]
  end
  subgraph external [Внешнее]
    GC[GigaChat API]
  end
  Web -->|"/api/* rewrite"| API
  Nginx --> Web
  Nginx --> API
  API --> PG
  API --> GC
```

**Prod** (`infra/docker-compose.prod.yml`): три сервиса — `postgres`, `api`, `web`. TLS и маршрутизация доменов — внешний **nginx-proxy** (jwilder) + Let's Encrypt. Redis в MVP **нет**; rate limits и состояние jobs — PostgreSQL + in-process счётчики при `UVICORN_WORKERS=1`.

## 2.2 Домены

| Домен | Назначение |
|-------|------------|
| `teacherflow.ru` | Основной UI |
| `api.teacherflow.ru` | FastAPI (OpenAPI `/docs`) |
| `share.teacherflow.ru` | Публичные раздатки (без ответов) |

Переменные: `PUBLIC_WEB_URL`, `PUBLIC_API_URL`, `PUBLIC_SHARE_URL`, `CORS_ALLOW_ORIGINS`.

## 2.3 Синхронный vs асинхронный путь

| Операция | Модель |
|----------|--------|
| CRUD задач, auth, health | Async handler + `AsyncSession` |
| `POST /variant_sets` (генерация) | Handler создаёт `generation_jobs`, возвращает **202**; работа в `asyncio.Task` |
| Тело пайплайна | Синхронный `run_pipeline()` в `asyncio.to_thread()` |
| LLM внутри пайплайна | Блокирующие HTTP-вызовы; ограничение параллелизма — `asyncio.Semaphore(llm_concurrency)` в `job_runner` |

Почему thread, а не чистый async в пайплайне: исторически единый синхронный orchestrator; event loop API остаётся отзывчивым для polling/SSE.

## 2.4 Поток генерации (end-to-end)

```mermaid
sequenceDiagram
  participant UI as Next.js
  participant API as FastAPI
  participant Job as job_runner Task
  participant Pipe as run_pipeline
  participant DB as PostgreSQL
  participant LLM as GigaChat
  UI->>API: POST /variant_sets
  API->>DB: insert variant_set, generation_job
  API-->>UI: 202 job_id
  API->>Job: spawn_generation_task
  loop poll / SSE
    UI->>API: GET /generation_jobs/{id}
    API-->>UI: status, step
  end
  Job->>Pipe: to_thread(run_pipeline)
  Pipe->>LLM: analyze / generate / judges
  Pipe-->>Job: PipelineResult
  Job->>DB: variants, job ok/partial/failed
```

Шаги пайплайна: [06-pipeline-and-llm.md](06-pipeline-and-llm.md).

## 2.5 Слои backend

```
HTTP routes (apps/api/routes/)
    → auth dependencies, ratelimit
    → services / прямые вызовы pipeline & exports
pipeline/          # доменная логика генерации
llm/               # единая точка вызова моделей
policies/          # YAML difficulty policies
prompts/           # markdown-шаблоны + fixtures
db/                # models, session, migrations
exports/           # PDF, DOCX, ZIP (Jinja + KaTeX static)
subjects/          # catalog.yaml, rollout
```

## 2.6 Frontend как BFF

Браузер ходит на **относительный** `/api/...`; `next.config.js` проксирует на `API_URL` (в dev — `http://api:8000` или localhost:8000). JWT хранится в `localStorage` (`tf_access_token`) — осознанный MVP-компромисс (см. `apps/web/lib/api-client.ts`).

## 2.7 Наблюдаемость

| Механизм | Где |
|----------|-----|
| `X-Request-ID` | `apps/api/middleware.py` |
| Structured logs | stdlib `logging`, уровень `LOG_LEVEL` |
| `generation_jobs` step / timing | `llm_wallclock_ms`, статусы |
| `GET /stats/summary`, `/stats/subject-metrics` | Метрики по предметам (rollout) |
| LLM call metrics | `apps/api/llm/metrics.py` (сброс на прогон пайплайна) |

Отдельного Prometheus в MVP нет; health: `/healthz`, `/readyz` (проверка Postgres).

## 2.8 Безопасность (кратко)

- Пароли: bcrypt (`apps/api/auth/hashing.py`).
- API: JWT HS256, `get_current_user` на защищённых роутах.
- Share-ссылки: slug без auth; ответы ученикам не отдаются.
- Rate limit: in-process (`apps/api/ratelimit.py`), лимит генераций/час.
- Секреты только в `.env`, не в git.
