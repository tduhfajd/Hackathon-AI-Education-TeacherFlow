import type { ZakazchikSection } from "@/lib/zakazchik/types";

/** Part II §G — Соответствие организаторам и ограничения. */
export const organizersLimitsSection: ZakazchikSection = {
  meta: {
    slug: "organizers-limits",
    title: "Организаторы и ограничения",
    description:
      "Готовый сервис, честные границы MVP и роль ученика.",
    audience: "Перед блоком «жёстких вопросов» — говорим сами",
    keywords: ["ограничения", "katex", "ocr", "organizers"],
    order: 70,
  },
  faq: [
    {
      id: "g-30",
      question: "Почему это готовый сервис для учителя, а не «полу-API»?",
      answer:
        "Полный UI: регистрация, dashboard, создание/редактирование заданий, генерация с прогрессом, карточки, экспорт, библиотека, классы, share/present, справка /help. OpenAPI есть для интеграторов, но primary persona — учитель в браузере, не разработчик с curl.\n\n" +
        "Landing и demo path согласованы с docs/HACKATHON-DEMO.md. Организаторы кейса 4 просили end-to-end продукт — мы его показываем live.",
      keywords: ["готовый сервис", "UI", "не API"],
    },
    {
      id: "g-31",
      question: "Ограничения, которые называем сами (формулы, OCR, предметы)",
      answer:
        "Формулы: KaTeX/LaTeX уже в MVP — TipTap Mathematics, предпросмотр в карточках, PDF через math_render + WeasyPrint. Честное ограничение: экзотические эталоны или битый LaTeX могут печататься не идеально — учитель проверяет PDF перед уроком; это не «формул нет».\n\n" +
        "OCR: Tesseract (+ опционально vision path) для фото; шумные сканы — риск ошибок, эталон нужно сверить.\n\n" +
        "Subject-agnostic _base.yaml — fallback, не обещание качества на физике/истории без gold-set.",
      keywords: ["katex", "ocr", "_base", "ограничения"],
    },
    {
      id: "g-32",
      question: "Ученик, share/present и почему нет геймификации",
      answer:
        "Кейс 4 — инструмент учителя. Ученик получает value через share-ссылку и печать/PDF; present — для доски. Аккаунт ученику не нужен для просмотра share.\n\n" +
        "Геймификация, автопроверка ответов, тетрадь с баллами — осознанно out of scope, чтобы не размыть фокус на генерации и контроле сложности. На вопрос «а где мотивация ученика» — «это следующий продуктовый слой, не MVP кейса 4».",
      keywords: ["ученик", "share", "геймификация"],
    },
  ],
};
