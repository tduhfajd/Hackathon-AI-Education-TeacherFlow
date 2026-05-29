# 5. Frontend (Next.js)

## 5.1 Стек и расположение

- **Next.js 14** App Router, **React 18**, **TypeScript**
- Стили: **Tailwind CSS**, компоненты в духе **shadcn/ui** (`apps/web/components/ui/`)
- Редактор: **TipTap**; формулы: **KaTeX** (`apps/web/lib/math/`)

Корень приложения: `apps/web/`.

## 5.2 Маршруты (App Router)

| Путь | Файл | Назначение |
|------|------|------------|
| `/` | `app/page.tsx` | Лендинг |
| `/login`, `/register` | `app/login/`, `app/register/` | Auth |
| `/dashboard` | `app/dashboard/page.tsx` | Список задач |
| `/tasks/[id]` | `app/tasks/[id]/page.tsx` | Генерация, карточки, доказательство равноценности |
| `/methodical` | `app/methodical/page.tsx` | CRUD методматериалов |
| `/tasks/[id]/present` | presentation mode | Демо на проекторе |
| `/library` | `app/library/page.tsx` | Библиотека / pin |
| `/classes`, `/classes/[id]` | классы | Roster, назначение |
| `/help`, `/help/[slug]` | справка | Help center |
| `/zakazchik`, `/zakazchik/[slug]` | для жюри/заказчика | Материалы кейса |
| `/share`, `/share/[slug]` | публичный просмотр | Без ответов |
| `/stats` | статистика | Метрики учителя |
| `/links` | QR-хаб ссылок | `/qr` → redirect в `next.config.js` |

`app/layout.tsx`, `globals.css` — общий каркас.

## 5.3 Прокси API

`apps/web/next.config.js`:

- `rewrites`: `/api/:path*` → `process.env.API_URL` (в Docker: `http://api:8000`).
- Публичные env для клиента: `NEXT_PUBLIC_API_URL`, `NEXT_PUBLIC_SHARE_URL`, `NEXT_PUBLIC_WEB_URL`.

Браузер всегда бьёт в same-origin `/api/...` — нет CORS на клиенте при корректном nginx/rewrite.

## 5.4 HTTP-клиент и auth

`apps/web/lib/api-client.ts`:

- `getToken()` / `setToken()` — `localStorage["tf_access_token"]`.
- Заголовок `Authorization: Bearer ...` на защищённых запросах.
- Типизированные обёртки над REST (tasks, variant_sets, jobs, …).

`components/auth/use-auth-guard.tsx` — редирект на `/login` без токена.

**Ограничение MVP:** токен в localStorage, не httpOnly cookie — учитывать при угроз-модели XSS.

## 5.5 Ключевые библиотеки (`lib/`)

| Модуль | Назначение |
|--------|------------|
| `api-client.ts` | Все вызовы backend |
| `use-public-config.ts` | `/config/public` (feature flags) |
| `use-subject-catalog.ts` | Каталог предметов |
| `quality-mode.ts` | fast / full для генерации |
| `pipeline-steps.ts` | Отображение шагов job |
| `variation-strategies.ts`, `variation-presets.ts` | Пресеты вариативности |
| `export-download.ts` | Скачивание PDF/DOCX/ZIP |
| `format-task-content.ts`, `sanitize-html.ts` | Рендер контента |
| `links-hub.ts` | Данные для `/links` |
| `site-origin.ts` | Абсолютные URL |
| `zakazchik/*` | Секции сайта заказчика |
| `help/*` | Каталог статей help |
| `components/variants/equivalence-proof/*` | Блок «Почему эти варианты равноценны» |
| `components/methodical/*` | Панели методсоветника (эталон + комплект) |

## 5.6 UI-потоки (связь с API)

### Создание и анализ

1. Форма задачи → `POST /api/tasks` (текст или upload → media).
2. Опционально `POST /api/tasks/{id}/analyze` → профиль на `tasks.analyzed_json`.

### Генерация

1. `POST /api/variant_sets` с `task_id`, `n`, `quality_mode`, variation params → **202** + `job_id`.
2. `use-generation-flow.ts` (и аналоги): polling `GET /generation_jobs/{id}` или SSE `.../stream`.
3. По завершении — `GET /variant_sets/{id}` с вариантами и вердиктами.

### Правка

- `PATCH` варианта, `POST` refine, regenerate одного idx, rollback — соответствующие endpoints в `routes/variants.py`.

### Классы и share

- Назначение: `routes/assignments.py`.
- Share: создание ссылки → страница `/share/[slug]` читает публичный API.

## 5.7 Help center (двойной источник)

- **Web:** `apps/web/content/help/*.tsx`
- **PDF:** `scripts/help_pdf_bodies.py` (должен совпадать по смыслу)

Перед релизом: `make help-pdf`, коммит `apps/web/public/help/teacherflow-help.pdf`. См. внутренний `docs/help-center.md` если есть локально.

## 5.8 Сборка и проверки

```bash
cd apps/web
npm run lint
npm run type-check
npm run build
```

В Docker prod: multi-stage `infra/Dockerfile.web`, `output: standalone`.

## 5.9 Расширение UI

1. Новая страница — `app/<route>/page.tsx` (+ `loading.tsx` / `error.tsx` по необходимости).
2. Строки UI — **русский** язык.
3. Переиспользовать `components/ui/` и паттерны из `DESIGN.md` (локально).
4. Новые API-вызовы — метод в `api-client.ts`, не разбросанный `fetch`.
