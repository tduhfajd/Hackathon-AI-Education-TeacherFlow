# TeacherFlow Web

Next.js 14 (App Router) + Tailwind + shadcn-style utilities. Day 1 scaffold —
real pages and components land in PRs Day 4–7.

## Local dev

```bash
cd apps/web
npm install
npm run dev    # http://localhost:3000, proxies /api/* → http://localhost:8000
```

Backend must be running separately (`make dev` from repo root).

## Layout (per plan §1.4)

- `app/` — App Router pages
  - `(auth)/login`, `(auth)/register` — auth screens (Day 4)
  - `(app)/dashboard`, `(app)/tasks/[id]`, `(app)/library` — teacher workspace
  - `share/[slug]` — public read-only variant set
  - `api/` — BFF route handlers (auth-cookie passthrough)
- `components/` — `EvaluationView`, `DiffViewer`, `VariantEditor`, `ParamForm`,
  `JudgeBadges`, `ExportMenu` — see plan §1.5 for `EvaluationView` contract.
- `lib/api-client.ts` — typed FastAPI wrapper.

## Env

| Var | Default | Purpose |
|---|---|---|
| `API_URL` | `http://localhost:8000` | Backend base URL for `next.config.js` rewrites |
