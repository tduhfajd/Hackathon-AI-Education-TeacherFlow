# 3. Локальная разработка

## 3.1 Требования

- **Docker** + Compose v2
- **Git**
- Для Python-скриптов вне контейнера: Python **3.12+**, `pip install -e ".[dev]"`
- Порты: **5432** (Postgres), **8000** (API), **3000** (web), **8080** (nginx в dev)

## 3.2 Первый запуск

```bash
git clone https://github.com/tduhfajd/Hackathon-AI-Education-TeacherFlow.git
cd Hackathon-AI-Education-TeacherFlow
cp .env.example .env
```

Минимальный `.env` без GigaChat:

```env
LLM_BACKEND=fake
```

```bash
make install          # venv: pip install -e ".[dev]"
make dev              # docker compose up --build
# в другом терминале, когда postgres поднялся:
make seed             # alembic upgrade head + seed policies
```

| URL | Назначение |
|-----|------------|
| http://localhost:8080 | Вход через nginx (как у учителя) |
| http://localhost:8000/docs | Swagger напрямую к API |
| http://localhost:3000 | Next.js напрямую (без nginx) |

## 3.3 Compose-сервисы (dev)

Файл: `infra/docker-compose.yml`

| Сервис | Образ / build | Порт |
|--------|---------------|------|
| `postgres` | postgres:16-alpine | 5432 |
| `api` | `infra/Dockerfile.api` | 8000 |
| `web` | `infra/Dockerfile.web` | 3000 |
| `nginx` | nginx:1.25 | 8080→80 |

Логи: `make logs`.

## 3.4 Запуск API без Docker (опционально)

```bash
source .venv/bin/activate
export $(grep -v '^#' .env | xargs)   # осторожно с пробелами в значениях
alembic upgrade head
uvicorn apps.api.main:app --reload --port 8000
```

Postgres должен быть доступен по `DATABASE_URL`.

## 3.5 Запуск web без Docker

```bash
cd apps/web
npm ci
npm run dev
```

`API_URL` в `.env` / `next.config.js` должен указывать на работающий API.

## 3.6 Живая генерация (GigaChat)

В `.env`:

```env
LLM_BACKEND=gigachat
GIGACHAT_AUTH_KEY=<base64 client_id:client_secret>
GIGACHAT_SCOPE=GIGACHAT_API_B2B
GIGACHAT_CA_BUNDLE=./infra/certs/russian_trusted_root_ca.crt
```

На тарифе **1 поток** (типично для хакатона):

```env
UVICORN_WORKERS=1
LLM_CONCURRENCY=1
JUDGE_PARALLELISM=1
JUDGE_BATCH_MODE=1
```

Перезапустить `api` после смены env.

## 3.7 Полезные Make-цели

| Команда | Назначение |
|---------|------------|
| `make help` | Список целей |
| `make test-fast` | Unit < 5 с (`@pytest.mark.fast`) |
| `make test` | Полный pytest |
| `make lint` | Ruff |
| `make smoke` | HTTP smoke (`scripts/smoke.py`) |
| `make eval-prompt PROMPT=analyzer FIXTURE=m01` | Один промпт × фикстура |
| `make goldset-smoke` | Fake + smoke tier (не полный gate) |
| `make goldset` | Live gate (нужен ключ GigaChat) |
| `make katex-assets` | Синхрон KaTeX в `apps/api/exports/static/` |

## 3.8 Pre-commit

Репозиторий рассчитан на `make test-fast` в pre-commit (< 5 с). Goldset на live LLM — вручную или в CI, не в каждом коммите.

## 3.9 Типичные проблемы

| Симптом | Решение |
|---------|---------|
| TLS ошибка GigaChat на macOS | `GIGACHAT_CA_BUNDLE=./infra/certs/russian_trusted_root_ca.crt` |
| `readyz` 503 | Postgres не готов; подождать / `make seed` |
| Генерация всегда fake-ответы | Проверить `LLM_BACKEND` в env контейнера `api` |
| CORS в браузере | Добавить origin в `CORS_ALLOW_ORIGINS` |
| Пустой каталог предметов | `SUBJECT_CATALOG_ENABLED=1`, при необходимости `SUBJECTS_ALL_ENABLED=1` |
