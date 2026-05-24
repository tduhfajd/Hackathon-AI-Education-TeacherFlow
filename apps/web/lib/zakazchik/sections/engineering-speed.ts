import type { ZakazchikSection } from "@/lib/zakazchik/types";

/** Part II §E — Инженерия и скорость. */
export const engineeringSpeedSection: ZakazchikSection = {
  meta: {
    slug: "engineering-speed",
    title: "Инженерия и скорость",
    description:
      "Ответ на «LLM bottleneck»: оптимизации pipeline и прозрачность вызовов.",
    audience: "Техническое жюри и вопросы про latency",
    keywords: ["скорость", "LLM", "gigachat", "pipeline"],
    order: 50,
  },
  faq: [
    {
      id: "e-20",
      question: "В чём была проблема скорости на GigaChat?",
      answer:
        "Наивный pipeline: analyzer + N генераций + 3 судьи × N вариантов + repair ≈ 20+ последовательных LLM-вызовов. На тарифе с ограничением параллелизма и 429 это минуты ожидания — неприемлемо для учителя на уроке.\n\n" +
        "Плюс один «fat prompt» без структуры даёт нестабильное качество — приходилось retry, что ещё удлиняло job.",
      keywords: ["bottleneck", "gigachat", "latency"],
    },
    {
      id: "e-21",
      question: "Какие оптимизации реально в коде?",
      answer:
        "• template_numbers (AIG): числовые варианты без LLM где возможно.\n" +
        "• Кэш analyzer: analyzed_profile в задаче — повторный запуск без re-analyze.\n" +
        "• Batched judges: structural_batch, difficulty_batch, profile_batch — меньше round-trips.\n" +
        "• cheap_gates: детерминированные отсечки до дорогих судей.\n" +
        "• Surgical repair: правка фрагмента, не весь вариант.\n" +
        "• Семафор asyncio(8) на все GigaChat-вызовы; backoff на 429.\n" +
        "• Retry budget на variant_set (4), wall-clock budget ~60 с на job.\n\n" +
        "Детали: README §«Как мы решили проблему скорости», docs/pipeline-speed-optimization-plan.md.",
      keywords: ["template_numbers", "cache", "batch", "repair"],
    },
    {
      id: "e-22",
      question: "Сколько LLM-вызовов и секунд ждать — честные цифры",
      answer:
        "Типично ~3–8 LLM-вызовов на комплект в оптимизированном pipeline (зависит от N, режима и числа repair). Быстрый режим — ориентир ~30–60 с для N≈7 на проде; полный — дольше, но в рамках 60-секундного wall-clock budget job (при превышении — controlled fail, не зависание worker).\n\n" +
        "Не обещаем фиксированные SLA: эталон с длинным текстом или много repair увеличивают время. Учитель видит прогресс job и итоговый llm_calls_total.",
      keywords: ["3-8", "30-60", "секунды"],
    },
    {
      id: "e-23",
      question: "Метрики llm_calls_total / skipped в UI — зачем жюри?",
      answer:
        "После генерации на странице задания отображается, сколько LLM-вызовов реально ушло в job (и что было пропущено cheap gates / template path). Это прозрачность: мы не скрываем «магию», можно сравнить быстрый vs полный режим на live-демо.\n\n" +
        "Поле хранится в generation_jobs / variant_sets в PostgreSQL.",
      keywords: ["llm_calls_total", "метрики", "UI"],
    },
    {
      id: "e-24",
      question: "LLMClient и версии промптов — воспроизводимость",
      answer:
        "Все LLM-вызовы только через apps/api/llm/LLMClient (fake | recorded | gigachat) — единый контракт, correlation ID, structured output (Pydantic).\n\n" +
        "Промпты в apps/api/prompts/*.md с frontmatter version / last_updated. Колонка variant_sets.prompt_versions_json задумана для записи версий на каждый прогон — важно для отладки регрессий.\n\n" +
        "Честно: на момент MVP запись версий в JSON при create job ещё заглушка ({}); frontmatter и дисциплина bump version — есть; автозаполнение в БД — ближайший техдолг, не «нет версионирования вообще».",
      keywords: ["LLMClient", "prompt", "version"],
    },
  ],
};
