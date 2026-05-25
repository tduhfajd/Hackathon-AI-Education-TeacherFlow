# Deploy — TeacherFlow on pet-server (Day 10)

Production target: **Docker Compose** on the home server (`188.64.136.8`), TLS via **Let's Encrypt**, domains per plan D9:

| Host | Service |
|------|---------|
| `teacherflow.ru` | Next.js (`web`) |
| `share.teacherflow.ru` | Same `web` (public `/share/[slug]`) |
| `www.teacherflow.ru` | 301 → `https://teacherflow.ru` |
| `api.teacherflow.ru` | FastAPI (`api`) — routes at `/`, not `/api` |

DNS: A-records for all hosts → `188.64.136.8`, TTL 300.

Git remote: `ssh://git@gitlab.vadimevgrafov.ru:2224/learning/teacherflow.git`

---

## Prerequisites

On **pet-server** (already present per `docs/ci-runner-setup.md`):

- Docker + Docker Compose v2
- `nginx-proxy` (jwilder) + `nginx-letsencrypt` (acme-companion), **or** host nginx + certbot
- GitLab runner (CI only)

On your laptop:

- Clone repo, copy secrets: `cp .env.example .env` and fill production values (never commit `.env`).

---

## Path A — jwilder/nginx-proxy (recommended on pet-server)

The host already runs `nginx-proxy` + Let's Encrypt. TeacherFlow containers only need `VIRTUAL_HOST` labels (set in `infra/docker-compose.prod.yml`).

### 1. Discover the proxy network name

```bash
ssh pet-server 'docker network ls | grep -i proxy'
```

Common names: `nginx-proxy`, `proxy`. Set in `.env`:

```env
NGINX_PROXY_NETWORK=nginx-proxy
```

### 2. Production `.env` (on server, in repo root)

```env
POSTGRES_PASSWORD=<strong-random>
LETSENCRYPT_EMAIL=you@example.com
JWT_SECRET=<strong-random>
LLM_BACKEND=gigachat
GIGACHAT_AUTH_KEY=<from Sber developer portal>
GIGACHAT_SCOPE=GIGACHAT_API_B2B
GIGACHAT_MODEL=GigaChat-Max
GIGACHAT_ASYNC=0
CORS_ALLOW_ORIGINS=https://teacherflow.ru,https://www.teacherflow.ru,https://share.teacherflow.ru
```

**Subject rollout (check on every deploy):**

| Variable | Recommended prod | Until full subject QA |
|---|---|---|
| `SUBJECT_CATALOG_ENABLED` | `1` | `1` |
| `SUBJECTS_ALL_ENABLED` | `0` | `1` only on staging/demo |
| `SUBJECTS_REPORT_ONLY_GOLDSET` | `1` | `1` |

Verify after deploy:

```bash
curl -s https://api.teacherflow.ru/config/public | jq .
# subjects_all_enabled should match your intent (false = demo-only in UI)
```

Before setting `SUBJECTS_ALL_ENABLED=1` in production: run `GOLDSET_TIER=smoke`
with live GigaChat locally or on runner; see `docs/goldset/schema.md` and
`docs/goldset/ROADMAP.md`.

Full rollout guide (flags vs goldset tiers): [subject-rollout.md](subject-rollout.md).
Quick check: `make rollout-check` or `API_URL=https://api.teacherflow.ru make rollout-check`.

Optional overrides:

```env
API_VIRTUAL_HOST=api.teacherflow.ru
WEB_VIRTUAL_HOST=teacherflow.ru,share.teacherflow.ru
```

### 3. Deploy

```bash
ssh pet-server
cd /path/to/teacherflow
git pull origin main
docker compose -f infra/docker-compose.prod.yml --env-file .env up -d --build
```

### 4. www redirect

`nginx-proxy` serves the same app on `www` unless you add a redirect snippet. On the host, create (once):

`/etc/nginx/vhost.d/www.teacherflow.ru_location`:

```nginx
return 301 https://teacherflow.ru$request_uri;
```

Then reload the proxy container.

### 5. Verify

From your laptop:

```bash
API_URL=https://api.teacherflow.ru make smoke
WEB_URL=https://teacherflow.ru make smoke   # optional front probe
```

Or:

```bash
API_URL=https://api.teacherflow.ru pytest -m smoke -q
```

Expect valid TLS and `200` on `/healthz` + `/readyz` (`database: ok`).

---

## Path B — bundled nginx + certbot

Use when **not** attaching to jwilder. Config template: `infra/nginx/teacherflow.prod.conf`.

1. Run app stack **without** publishing 80/443 on app containers (internal network only).
2. Run host or sidecar nginx with that config + certbot multi-domain cert:

```bash
certbot certonly --nginx \
  -d teacherflow.ru -d www.teacherflow.ru \
  -d api.teacherflow.ru -d share.teacherflow.ru
```

3. Point nginx `upstream` blocks at `teacherflow-api:8000` and `teacherflow-web:3000` on the compose network.

---

## Local dev stack (unchanged)

```bash
make dev          # infra/docker-compose.yml — hot reload, :8080 nginx, :3000 web, :8000 api
make smoke        # API_URL=http://localhost:8000
```

---

## Smoke / monitoring

| Command | Purpose |
|---------|---------|
| `make smoke` | `/healthz` + `/readyz` on `API_URL` (default `http://localhost:8000`) |
| `make smoke-deploy` | Same, defaults to `https://api.teacherflow.ru` |
| `pytest -m smoke` | CI/manual gate against live stack; requires `API_URL` |
| `GET /stats/subject-metrics` | In-process counters by subject (auth); also on `/stats` in web UI |

`/readyz` returns **503** if Postgres is unreachable (`database: fail`). Redis and GigaChat stay `skipped` — goldset CI covers LLM quality.

---

## Rollback

```bash
docker compose -f infra/docker-compose.prod.yml down
git checkout <previous-tag>
docker compose -f infra/docker-compose.prod.yml --env-file .env up -d --build
```

Postgres data persists in volume `teacherflow-prod_postgres_data` (compose project name prefix may vary).

---

## Related docs

- `docs/ci-runner-setup.md` — GitLab runner on the same host
- `instructions-and-cases/plan.md` — D9 domains, Day 10 checkpoint
- `CLAUDE.md` — agent contracts (no secrets in git, MR-only to `main`)
