"""HTML landing page for the API root (api.teacherflow.ru)."""

from __future__ import annotations

from html import escape

from apps.api.config import Settings

_API_VERSION = "0.1.0"


def render_api_landing_html(settings: Settings) -> str:
    api_base = settings.public_api_url.rstrip("/")
    web_url = settings.public_web_url.rstrip("/")
    share_base = settings.public_share_url.rstrip("/").removesuffix("/share")
    help_url = f"{web_url}/help"
    zakazchik_pipeline_url = f"{web_url}/zakazchik/pipeline"
    env_label = {
        "development": "Development",
        "staging": "Staging",
        "production": "Production",
    }.get(settings.app_env, settings.app_env)

    title = "TeacherFlow API"
    tagline = "ИИ-генератор вариантов учебных заданий для учителей"
    description = (
        "REST API: эталон → анализ профиля сложности → генерация 2–10 вариантов "
        "(шаблон или GigaChat Pro) → проверки и голосование по YAML-политикам → "
        "экспорт PDF/DOCX, классы и публичные ссылки для учеников. "
        "Качество фиксируется эталонным набором (goldset) на каждом релизе."
    )

    cards = [
        (
            "Документация",
            "OpenAPI · Swagger UI · схемы запросов и ответов",
            f"{api_base}/docs",
            "Открыть Swagger",
        ),
        (
            "ReDoc",
            "Альтернативный просмотр спецификации API",
            f"{api_base}/redoc",
            "Открыть ReDoc",
        ),
        (
            "Веб-приложение",
            "Рабочий стол учителя — задания, варианты, классы",
            web_url,
            "Перейти на сайт",
        ),
        (
            "Цепочка генерации",
            "Схема пайплайна и роль goldset — для заказчика и жюри",
            zakazchik_pipeline_url,
            "О проекте",
        ),
        (
            "Справка",
            "База знаний и сценарии без входа",
            help_url,
            "Читать справку",
        ),
        (
            "FAQ для жюри",
            "Шпаргалка Q&A на защиту — поиск по вопросам",
            f"{web_url}/jury-faq.html",
            "FAQ жюри",
        ),
        (
            "Демо-материалы",
            "TXT-методички и скриншоты эталонов для проверки на защите",
            "https://gitlab.vadimevgrafov.ru/learning/teacherflow/-/tree/main/demo-materials",
            "Открыть demo-materials",
        ),
        (
            "Liveness",
            "Проверка, что процесс API отвечает",
            f"{api_base}/healthz",
            "GET /healthz",
        ),
        (
            "Readiness",
            "Готовность к трафику (БД и зависимости)",
            f"{api_base}/readyz",
            "GET /readyz",
        ),
    ]

    features = [
        (
            "Цепочка генерации",
            "Анализатор → генератор (шаблон или GigaChat) → дешёвые проверки → "
            "3 судьи → голосование YAML → починка брака → сохранение в БД.",
        ),
        (
            "Эталонный набор (goldset)",
            "Около 50 сцен по каталогу предметов и 9 антипримеров; на PR — "
            "≥80% успеха на хороших парах и ≥80% отказов на плохих (живая GigaChat).",
        ),
        (
            "Контроль сложности",
            "Профиль из 5 метрик и согласование с LLM-судьями — вариант не "
            "«проще» и не «сложнее» эталона без пометки.",
        ),
        (
            "Методматериалы",
            "CRUD методичек и КТП; два совещательных контура: проверка эталона "
            "до генерации и комплекта после (fail-open, вне idempotency pipeline).",
        ),
        (
            "Доказательство равноценности",
            "UI-блок «Почему эти варианты равноценны»: отпечаток по 5 осям "
            "профиля + заключения судей для учителя.",
        ),
        (
            "Экспорт и раздача",
            "PDF, DOCX, ZIP по вариантам; публичные ссылки на share.teacherflow.ru "
            "без ответов.",
        ),
        (
            "Классы и назначения",
            "Распределение вариантов по ученикам, перемешивание, ключ для учителя.",
        ),
        (
            "Предметы",
            "Ядро: математика 5–9 и английский A2–B1; каталог предметов расширяется "
            "с отдельными политиками и goldset-сценами.",
        ),
    ]

    pipeline_steps = [
        ("1", "Анализатор", "профиль сложности, инварианты, предмет"),
        ("2", "Генератор", "шаблон без LLM или GigaChat Pro → черновик N вариантов"),
        ("3", "Дешёвые проверки", "ответы, похожесть, явные нарушения"),
        ("4–5", "Судьи + голосование", "структура, сложность, смысл; пороги YAML"),
        ("6", "Починка", "только бракованные варианты, до 4 попыток на комплект"),
        ("✓", "Сохранение", "библиотека, вердикты, экспорт"),
    ]

    card_html = "\n".join(
        f"""<a class="card" href="{escape(href)}" rel="noopener">
  <h3>{escape(name)}</h3>
  <p>{escape(blurb)}</p>
  <span class="card-cta">{escape(cta)} →</span>
</a>"""
        for name, blurb, href, cta in cards
    )

    feature_html = "\n".join(
        f"""<li>
  <strong>{escape(name)}</strong>
  <span>{escape(text)}</span>
</li>"""
        for name, text in features
    )

    pipeline_html = "\n".join(
        f"""<li class="pipe-step">
  <span class="pipe-num">{escape(num)}</span>
  <div>
    <strong>{escape(title_s)}</strong>
    <span>{escape(detail)}</span>
  </div>
</li>"""
        for num, title_s, detail in pipeline_steps
    )

    return f"""<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <meta name="description" content="{escape(description)}" />
  <meta name="robots" content="index, follow" />
  <title>{escape(title)}</title>
  <link rel="icon" href="{escape(web_url)}/favicon.ico" />
  <style>
    :root {{
      --bg: #f8fafc;
      --surface: #ffffff;
      --text: #0f172a;
      --muted: #64748b;
      --primary: #3d52d5;
      --primary-dark: #3347c4;
      --border: #e2e8f0;
      --shadow: 0 1px 2px rgba(15, 23, 42, 0.06), 0 8px 24px rgba(61, 82, 213, 0.08);
      --radius: 12px;
      --font: Inter, "Segoe UI", system-ui, -apple-system, sans-serif;
      --mono: ui-monospace, "Cascadia Code", "SF Mono", Menlo, monospace;
    }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      font-family: var(--font);
      color: var(--text);
      background: var(--bg);
      line-height: 1.55;
      min-height: 100vh;
    }}
    .mesh {{
      position: fixed;
      inset: 0;
      z-index: -1;
      background:
        radial-gradient(ellipse 80% 50% at 10% -10%, rgba(61, 82, 213, 0.12), transparent),
        var(--bg);
    }}
    .wrap {{
      max-width: 1040px;
      margin: 0 auto;
      padding: 2.5rem 1.25rem 4rem;
    }}
    header {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 1rem;
      margin-bottom: 2.5rem;
    }}
    .logo-link {{
      display: inline-flex;
      align-items: center;
      text-decoration: none;
    }}
    .logo-link img {{
      height: 2.25rem;
      width: auto;
    }}
    .badges {{
      display: flex;
      flex-wrap: wrap;
      gap: 0.5rem;
      align-items: center;
    }}
    .badge {{
      font-size: 0.75rem;
      font-weight: 600;
      letter-spacing: 0.02em;
      padding: 0.35rem 0.65rem;
      border-radius: 999px;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--muted);
    }}
    .badge--env {{
      border-color: rgba(61, 82, 213, 0.35);
      color: var(--primary-dark);
      background: rgba(61, 82, 213, 0.08);
    }}
    .hero {{
      margin-bottom: 2.5rem;
    }}
    .hero h1 {{
      font-size: clamp(2rem, 5vw, 2.75rem);
      font-weight: 700;
      letter-spacing: -0.03em;
      line-height: 1.15;
      margin-bottom: 0.75rem;
    }}
    .hero .tagline {{
      font-size: clamp(1.05rem, 2.5vw, 1.25rem);
      color: var(--muted);
      max-width: 42rem;
      margin-bottom: 1.25rem;
    }}
    .hero .lead {{
      max-width: 44rem;
      font-size: 1rem;
      color: #334155;
    }}
    .hero-actions {{
      display: flex;
      flex-wrap: wrap;
      gap: 0.75rem;
      margin-top: 1.75rem;
    }}
    .btn {{
      display: inline-flex;
      align-items: center;
      justify-content: center;
      padding: 0.65rem 1.25rem;
      border-radius: 8px;
      font-size: 0.9375rem;
      font-weight: 600;
      text-decoration: none;
      transition: background 0.15s, transform 0.15s;
    }}
    .btn-primary {{
      background: var(--primary);
      color: #fff;
    }}
    .btn-primary:hover {{
      background: var(--primary-dark);
      transform: translateY(-1px);
    }}
    .btn-ghost {{
      background: var(--surface);
      color: var(--text);
      border: 1px solid var(--border);
    }}
    .btn-ghost:hover {{
      border-color: var(--primary);
      color: var(--primary-dark);
    }}
    .grid {{
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
      gap: 1rem;
      margin-bottom: 2.5rem;
    }}
    .card {{
      display: flex;
      flex-direction: column;
      gap: 0.5rem;
      padding: 1.25rem 1.35rem;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      box-shadow: var(--shadow);
      text-decoration: none;
      color: inherit;
      transition: border-color 0.15s, transform 0.15s;
    }}
    .card:hover {{
      border-color: rgba(61, 82, 213, 0.45);
      transform: translateY(-2px);
    }}
    .card h3 {{
      font-size: 1.05rem;
      font-weight: 650;
    }}
    .card p {{
      font-size: 0.875rem;
      color: var(--muted);
      flex: 1;
    }}
    .card-cta {{
      font-size: 0.8125rem;
      font-weight: 600;
      color: var(--primary);
    }}
    .panel {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 1.5rem 1.75rem;
      box-shadow: var(--shadow);
      margin-bottom: 2rem;
    }}
    .panel h2 {{
      font-size: 1.125rem;
      margin-bottom: 0.35rem;
    }}
    .panel-intro {{
      font-size: 0.875rem;
      color: var(--muted);
      margin-bottom: 1.25rem;
      max-width: 40rem;
    }}
    .panel-link {{
      font-size: 0.875rem;
      font-weight: 600;
      color: var(--primary);
      text-decoration: none;
    }}
    .panel-link:hover {{ text-decoration: underline; }}
    .features {{
      list-style: none;
      display: grid;
      gap: 1rem;
    }}
    @media (min-width: 640px) {{
      .features {{ grid-template-columns: 1fr 1fr; }}
    }}
    .features li {{
      display: flex;
      flex-direction: column;
      gap: 0.25rem;
    }}
    .features strong {{
      font-size: 0.9375rem;
    }}
    .features span {{
      font-size: 0.875rem;
      color: var(--muted);
    }}
    .pipeline {{
      list-style: none;
      display: flex;
      flex-direction: column;
      gap: 0;
      margin-top: 0.5rem;
    }}
    .pipe-step {{
      display: flex;
      gap: 0.85rem;
      align-items: flex-start;
      padding: 0.65rem 0;
      border-left: 2px solid var(--border);
      margin-left: 0.65rem;
      padding-left: 1.1rem;
      position: relative;
    }}
    .pipe-step:last-child {{
      border-left-color: transparent;
    }}
    .pipe-num {{
      flex-shrink: 0;
      width: 1.75rem;
      height: 1.75rem;
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 0.75rem;
      font-weight: 700;
      border-radius: 8px;
      background: rgba(61, 82, 213, 0.1);
      color: var(--primary-dark);
      margin-left: -1.85rem;
      position: relative;
      z-index: 1;
      border: 2px solid var(--surface);
    }}
    .pipe-step strong {{
      display: block;
      font-size: 0.9rem;
      margin-bottom: 0.15rem;
    }}
    .pipe-step span {{
      font-size: 0.8125rem;
      color: var(--muted);
    }}
    .endpoints {{
      font-family: var(--mono);
      font-size: 0.8125rem;
      color: var(--muted);
      display: flex;
      flex-wrap: wrap;
      gap: 0.5rem 1.25rem;
      margin-top: 0.75rem;
    }}
    .endpoints a {{
      color: var(--primary);
      text-decoration: none;
    }}
    .endpoints a:hover {{ text-decoration: underline; }}
    footer {{
      padding-top: 1.5rem;
      border-top: 1px solid var(--border);
      font-size: 0.8125rem;
      color: var(--muted);
      display: flex;
      flex-wrap: wrap;
      gap: 0.5rem 1.5rem;
      justify-content: space-between;
    }}
    footer a {{
      color: var(--primary);
      text-decoration: none;
    }}
    footer a:hover {{ text-decoration: underline; }}
  </style>
</head>
<body>
  <div class="mesh" aria-hidden="true"></div>
  <div class="wrap">
    <header>
      <a class="logo-link" href="{escape(web_url)}" aria-label="TeacherFlow — на главную">
        <img src="{escape(web_url)}/logo.png" alt="TeacherFlow" width="180" height="35" />
      </a>
      <div class="badges">
        <span class="badge badge--env">{escape(env_label)}</span>
        <span class="badge">v{_API_VERSION}</span>
        <span class="badge">Кейс 4 · СберОбразование × Школа 21</span>
      </div>
    </header>

    <section class="hero">
      <h1>{escape(title)}</h1>
      <p class="tagline">{escape(tagline)}</p>
      <p class="lead">{escape(description)}</p>
      <div class="hero-actions">
        <a class="btn btn-primary" href="{escape(api_base)}/docs">Документация API</a>
        <a class="btn btn-ghost" href="{escape(web_url)}">Открыть приложение</a>
      </div>
      <p class="endpoints">
        <a href="{escape(api_base)}/openapi.json">openapi.json</a>
        <a href="{escape(share_base)}">share.teacherflow.ru</a>
        <span>Auth: Bearer JWT</span>
      </p>
    </section>

    <div class="grid">
      {card_html}
    </div>

    <section class="panel">
      <h2>Цепочка генерации</h2>
      <p class="panel-intro">
        От эталона до готового комплекта — шесть этапов с гибридом шаблона и GigaChat.
        Подробная схема и роль goldset — на странице для заказчика.
      </p>
      <ol class="pipeline">
        {pipeline_html}
      </ol>
      <p style="margin-top: 1rem">
        <a class="panel-link" href="{escape(zakazchik_pipeline_url)}">
          Полная схема и goldset →
        </a>
      </p>
    </section>

    <section class="panel">
      <h2>Возможности платформы</h2>
      <ul class="features">
        {feature_html}
      </ul>
    </section>

    <footer>
      <span>© TeacherFlow · хакатон «ИИ для образования»</span>
      <span>
        <a href="{escape(web_url)}">teacherflow.ru</a>
        ·
        <a href="https://t.me/vadim_evgrafov">@vadim_evgrafov</a>
      </span>
    </footer>
  </div>
</body>
</html>"""
