import type { ZakazchikSection } from "@/lib/zakazchik/types";

/** Part II §F — Технический контур. */
export const techStackSection: ZakazchikSection = {
  meta: {
    slug: "tech-stack",
    title: "Технический контур",
    description:
      "Стек, async jobs, прод, CI и безопасность — для технических членов жюри.",
    audience: "Инженеры и DevOps в жюри",
    keywords: ["архитектура", "fastapi", "nextjs", "CI", "безопасность"],
    order: 60,
  },
  faq: [
    {
      id: "f-25",
      question: "Стек и monorepo — что где живёт?",
      answer:
        "• Frontend: Next.js 14 App Router, Tailwind, shadcn/ui — apps/web.\n" +
        "• Backend: FastAPI, Python 3.12, Pydantic v2 — apps/api.\n" +
        "• PostgreSQL: задачи, variant_sets, jobs, пользователи — Alembic migrations.\n" +
        "• Redis: в docker-compose для prod/dev; rate limit на hot path пока in-process (apps/api/ratelimit.py) — Redis как следующий шаг масштабирования.\n\n" +
        "Pipeline: apps/api/pipeline/ (orchestrator, judges, voting, repair).",
      keywords: ["next.js", "fastapi", "postgres", "redis"],
    },
    {
      id: "f-26",
      question: "Async jobs, polling, idempotency — без Celery",
      answer:
        "Генерация — asyncio.Task + строка generation_jobs; UI polling GET /generation_jobs/{id} ~2 с. Намеренно без Celery/RQ и FastAPI BackgroundTasks (не блокируем worker).\n\n" +
        "Idempotency: variant_sets.idempotency_key = hash(task, params, user) — повторный клик «Сгенерировать» не плодит параллельные pipeline.\n\n" +
        "X-Request-ID в middleware — сквозная трассировка логов и LLM.",
      keywords: ["async", "polling", "idempotency", "celery"],
    },
    {
      id: "f-27",
      question: "Продакшен: домены и деплой",
      answer:
        "Live: teacherflow.ru (web), api.teacherflow.ru (API + OpenAPI /docs), share.teacherflow.ru (публичная раздача).\n\n" +
        "Pet-server: Docker Compose (infra/docker-compose.prod.yml), nginx, Let's Encrypt. Процедура: docs/deploy.md.\n\n" +
        "Для жюри: можно открыть prod без localhost; demo-аккаунт или регистрация на месте.",
      keywords: ["teacherflow.ru", "deploy", "docker"],
    },
    {
      id: "f-28",
      question: "CI: self-hosted runner и gold-set на live GigaChat",
      answer:
        ".gitlab-ci.yml: runner с тегами docker, teacherflow. На PR: pytest -m fast (<5 с), lint; goldset + antipattern с LLM_BACKEND=gigachat (GIGACHAT_ASYNC=1) когда ключ есть.\n\n" +
        "Pass-rate <80% gold-set или reject-rate <80% antipatterns — блок merge. Recorded cassettes для детерминизма без ключа в dev.\n\n" +
        "Это доказательство, что методология не «сломалась вчера ночью».",
      keywords: ["CI", "gitlab", "goldset"],
    },
    {
      id: "f-29",
      question: "Безопасность: что реализовано",
      answer:
        "• Пароли: bcrypt (apps/api/auth/hashing.py).\n" +
        "• Сессии/API: JWT.\n" +
        "• Rate limiting на auth и hot endpoints.\n" +
        "• HTML sanitize при экспорте/рендере (XSS).\n" +
        "• Секреты в GitLab CI variables / .env, не в git.\n\n" +
        "Не scope MVP: ЕСИА, школьный SSO, formal pentest — в roadmap для пилота в школе.",
      keywords: ["bcrypt", "jwt", "rate limit", "sanitize"],
    },
  ],
};
