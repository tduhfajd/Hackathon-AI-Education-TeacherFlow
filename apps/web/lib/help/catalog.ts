/** Help center article registry — metadata for nav, search, and routes. */

export type HelpArticleMeta = {
  slug: string;
  title: string;
  description: string;
  /** Search keywords (Russian, lowercase ok). */
  keywords: string[];
  order: number;
};

export const HELP_ARTICLES: HelpArticleMeta[] = [
  {
    slug: "start",
    title: "С чего начать",
    description:
      "Пять шагов: регистрация, эталон, генерация, правка и раздача классу.",
    keywords: ["начало", "старт", "регистрация", "первый раз"],
    order: 10,
  },
  {
    slug: "beginner-mode",
    title: "Режим новичка",
    description:
      "Подсказки при наведении на неочевидные элементы интерфейса.",
    keywords: [
      "новичок",
      "подсказка",
      "подсказки",
      "hover",
      "обучение",
      "интерфейс",
    ],
    order: 12,
  },
  {
    slug: "create-task",
    title: "Создать задание",
    description: "Название, предмет, текст или файл с условием.",
    keywords: [
      "создать",
      "загрузить",
      "файл",
      "pdf",
      "docx",
      "фото",
      "класс",
      "предмет",
      "каталог",
      "бета",
      "6 класс",
    ],
    order: 20,
  },
  {
    slug: "methodical",
    title: "Методматериалы",
    description:
      "Загрузка методичек и КТП, проверка эталона и комплекта по вашим документам.",
    keywords: [
      "методматериалы",
      "методичка",
      "ктп",
      "фоп",
      "критерии",
      "советник",
      "проверка",
    ],
    order: 35,
  },
  {
    slug: "reference",
    title: "Эталон",
    description:
      "Исходное задание, правка, анализ эталона — зачем и как пользоваться.",
    keywords: [
      "эталон",
      "условие",
      "редактировать",
      "анализ",
      "инвариант",
      "вариативные",
      "проанализировать",
    ],
    order: 30,
  },
  {
    slug: "generate",
    title: "Сгенерировать варианты",
    description:
      "Стратегии вариации, закреплённые фрагменты, диапазон чисел, разные ответы.",
    keywords: [
      "генерация",
      "сгенерировать",
      "режим",
      "быстрый",
      "полный",
      "стратегия",
      "числа",
      "контекст",
      "синонимы",
      "фрагмент",
      "не менять",
      "выделение",
      "диапазон",
      "ответы",
      "repair",
      "пресет",
    ],
    order: 40,
  },
  {
    slug: "variants",
    title: "Карточки вариантов",
    description: "Статусы, правка, перегенерация, уточнение.",
    keywords: ["вариант", "карточка", "судья", "проверка", "жёлтый"],
    order: 50,
  },
  {
    slug: "export-and-share",
    title: "Экспорт и раздача",
    description: "PDF, DOCX, ссылка для ученика, режим «На экран».",
    keywords: ["pdf", "docx", "скачать", "поделиться", "печать", "share"],
    order: 60,
  },
  {
    slug: "classes",
    title: "Классы",
    description: "Список учеников и назначение вариантов.",
    keywords: ["класс", "ученик", "раздача", "импорт"],
    order: 70,
  },
  {
    slug: "library",
    title: "Библиотека",
    description: "Поиск, закрепление и прошлые задания.",
    keywords: ["библиотека", "поиск", "закрепить"],
    order: 80,
  },
  {
    slug: "stats",
    title: "Статистика",
    description: "Сводка по заданиям и генерациям.",
    keywords: ["статистика", "цифры"],
    order: 90,
  },
  {
    slug: "troubleshooting",
    title: "Если что-то пошло не так",
    description: "Ошибки генерации, долгое ожидание, предупреждения.",
    keywords: ["ошибка", "не работает", "долго", "помощь"],
    order: 100,
  },
  {
    slug: "glossary",
    title: "Словарь терминов",
    description: "Эталон, комплект, режимы — простыми словами.",
    keywords: ["глоссарий", "термины", "словарь"],
    order: 110,
  },
];

export const HELP_BY_SLUG: Record<string, HelpArticleMeta> = Object.fromEntries(
  HELP_ARTICLES.map((a) => [a.slug, a]),
);

export const HELP_SLUGS = HELP_ARTICLES.map((a) => a.slug);
