import type { ZakazchikSection } from "@/lib/zakazchik/types";

/** Part II §D — Методология. */
export const methodologySection: ZakazchikSection = {
  meta: {
    slug: "methodology",
    title: "Методология",
    description:
      "Профиль сложности, судьи, gold-set и честные границы обещаний.",
    audience: "Методисты и жюри по качеству ИИ",
    keywords: ["methodology", "судьи", "gold-set", "сложность"],
    order: 40,
  },
  faq: [
    {
      id: "d-15",
      question: "5-осевой Difficulty Profile и YAML-политики — в двух словах и подробнее",
      answer:
        "Профиль описывает эталон по пяти осям: steps (число шагов решения), operations (операции/навыки), bloom_level, lexical_complexity, answer_form. Analyzer извлекает профиль из эталона; генератор и судьи держат вариант в допустимых коридорах.\n\n" +
        "Пороги и веса — в версионируемых YAML: apps/api/policies/math.yaml, english.yaml, _base.yaml (fallback). Смена порога = bump policy_version + прогон gold-set.\n\n" +
        "Полная спецификация: docs/difficulty-methodology.md. В UI учитель не видит оси как таблицу — видит понятные вердикты.",
      keywords: ["5 осей", "yaml", "policies"],
    },
    {
      id: "d-16",
      question: "Три LLM-судьи, голосование и repair — почему не один промпт?",
      answer:
        "Три роли: structural (структура и инварианты), difficulty (профиль сложности), semantic (смысл и предмет). Каждый возвращает structured verdict; voting.py агрегирует (консенсус / majority / reject).\n\n" +
        "Repair — точечная перегенерация проблемного фрагмента по feedback судей, а не «ещё раз весь вариант с temperature 0.9». Это снижает drift и стоимость.\n\n" +
        "Ответ на «один судья ошибся»: три независимых голоса + детерминированные cheap gates до LLM.",
      keywords: ["судьи", "голосование", "repair"],
    },
    {
      id: "d-17",
      question: "Gold-set 15 пар и antipattern bench — объективный gate в CI",
      answer:
        "docs/goldset/: 15 пар (10 math 5–6 + 5 english A2) с эталоном, эталонным «хорошим» вариантом и reject-кейсами. tests/goldset.py — pass-rate ≥80%; tests/antipattern.py — reject-rate ≥80% на 7 антипаттернах.\n\n" +
        "На каждый PR в CI: LLM_BACKEND=gigachat (или recorded/fake без ключа). Это ответ жюри «покажите, что не рулетка» — методология зафиксирована в данных, не в устном обещании.\n\n" +
        "Ручная правка goldset — только через PR и make goldset, не silent drift.",
      keywords: ["gold-set", "antipattern", "CI", "80%"],
    },
    {
      id: "d-18",
      question: "Режимы «Быстрый» и «Полный» — честность в UI",
      answer:
        "Быстрый: template_numbers / детерминированные проверки, без LLM-судей — черновик за ~30–60 с для N≈7, когда учителю нужна скорость (домашка, черновик раздатки).\n\n" +
        "Полный: полный pipeline с тремя судьями — для контрольной; дольше, но с методической страховкой. В UI явно подписано, что в быстром режиме нет «консенсуса 3 судей» — не вводим в заблуждение.\n\n" +
        "quality_mode сохраняется в variant_set; после генерации показывается llm_calls_total.",
      keywords: ["быстрый", "полный", "режим"],
    },
    {
      id: "d-19",
      question: "Что мы сознательно НЕ обещаем?",
      answer:
        "• IRT и строгую психометрическую эквивалентность форм.\n" +
        "• 100% совпадение с экспертом-методистом на любом эталоне.\n" +
        "• Автоматическую проверку решений ученика (вне scope кейса 4).\n" +
        "• Качество на всех предметах без отдельной калибровки (_base — fallback).\n" +
        "• Замену банка ФИПИ / ОГЭ / ЕГЭ.\n\n" +
        "Обещаем: прозрачный pipeline, политики, судей, gold-set gate и честные ограничения в продукте.",
      keywords: ["не обещаем", "IRT", "ограничения"],
    },
  ],
};
