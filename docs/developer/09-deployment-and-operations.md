# 9. Деплой и эксплуатация

## 9.1 Окружения

| Окружение | Compose | Домены |
|-----------|---------|--------|
| Local dev | `infra/docker-compose.yml` | localhost:8080 |
| Production | `infra/docker-compose.prod.yml` | teacherflow.ru, api.*, share.* |

`APP_ENV=production` на prod; секреты только в `.env` на сервере.

## 9.2 Production compose

Файл: `infra/docker-compose.prod.yml`

| Сервис | Описание |
|--------|----------|
| `postgres` | Данные в volume |
| `api` | `Dockerfile.api.prod`, uvicorn workers (`UVICORN_WORKERS`) |
| `web` | `Dockerfile.web.prod`, Next standalone |

**Нет Redis** в текущем compose. Планируется при горизонтальном масштабировании (см. README «Развитие инфраструктуры»).

### TLS и reverse proxy

Контейнеры подключаются к внешней сети **nginx-proxy** (`NGINX_PROXY_NETWORK`):

- Labels `VIRTUAL_HOST`, `LETSENCRYPT_HOST`, `LETSENCRYPT_EMAIL`
- Отдельные хосты: `WEB_VIRTUAL_HOST`, `API_VIRTUAL_HOST`

## 9.3 Первичный деплой (pet-server)

```bash
git clone https://github.com/tduhfajd/Hackathon-AI-Education-TeacherFlow.git
cd Hackathon-AI-Education-TeacherFlow
cp .env.example .env
# Заполнить обязательно:
# POSTGRES_PASSWORD, JWT_SECRET, GIGACHAT_*,
# LETSENCRYPT_EMAIL, CORS_ALLOW_ORIGINS, NGINX_PROXY_NETWORK

docker compose -f infra/docker-compose.prod.yml --env-file .env up -d --build
```

Make-обёртки: `make prod-up`, `make prod-down` (см. `Makefile`).

## 9.4 Обязательные переменные prod

| Переменная | Назначение |
|------------|------------|
| `POSTGRES_PASSWORD` | Пароль БД |
| `JWT_SECRET` | Длинный случайный ключ |
| `GIGACHAT_AUTH_KEY` | Live генерация |
| `GIGACHAT_CA_BUNDLE` | В Docker часто system store; локально — `infra/certs/...` |
| `CORS_ALLOW_ORIGINS` | `https://teacherflow.ru` (+ dev origins при необходимости) |
| `PUBLIC_*_URL` | Канонические URL для ссылок в письмах/экспорте |
| `LETSENCRYPT_EMAIL` | ACME |
| `NGINX_PROXY_NETWORK` | Имя docker network proxy |

Полный список: `.env.example` секция «Production deploy».

## 9.5 Health checks

| Endpoint | Смысл |
|----------|-------|
| `GET /healthz` | Процесс жив |
| `GET /readyz` | Postgres доступен |

```bash
curl -s https://api.teacherflow.ru/healthz
curl -s https://api.teacherflow.ru/readyz
```

## 9.6 Обновление релиза

```bash
cd /srv/teacherflow   # типичный путь
git fetch && git checkout main && git pull
docker compose -f infra/docker-compose.prod.yml --env-file .env up -d --build
```

При миграциях:

```bash
docker compose -f infra/docker-compose.prod.yml exec api alembic upgrade head
```

Или однократно через `make seed` в контейнере api (осторожно на prod — только migrate если seed не нужен).

## 9.7 Мониторинг (MVP)

- Логи контейнеров: `docker compose logs -f api web`
- Correlation: заголовок `X-Request-ID` от клиента/прокси
- Таблица `generation_jobs` — `error_code`, `error_detail`, `llm_wallclock_ms`
- UI `/stats` для учителя — не замена APM

Рекомендация при росте: внешний uptime на `/healthz`, алерт на рост `failed` jobs.

## 9.8 Производительность GigaChat (1 поток)

Типичные prod-настройки для тарифа с одним потоком API:

```env
UVICORN_WORKERS=1
LLM_CONCURRENCY=1
JUDGE_PARALLELISM=1
JUDGE_BATCH_MODE=1
```

Оптимизации пайплайна: кэш analyze, batched judges, `template_numbers`, режим `fast` в UI.

## 9.9 Откат

1. `git checkout <previous-tag>` на сервере.
2. `docker compose ... up -d --build`.
3. Откат миграций Alembic — только если ревизия обратима (`alembic downgrade -1`); на prod согласовать с бэкапом БД.

Данные вариантов после downgrade схемы могут быть несовместимы — предпочтительнее forward-only migrations + fix forward.

## 9.10 Секреты и доступ

- `.env` не в git.
- CI secrets — GitLab CI/CD Variables (`GIGACHAT_AUTH_KEY` для gate).
- SSH на pet-server — вне репозитория.

## 9.11 Посадочные и статика

- `/links`, `/qr` — статический хаб в Next (`apps/web/app/links/`).
- Help PDF: `apps/web/public/help/teacherflow-help.pdf` после `make help-pdf`.
