import { getWebOrigin } from "@/lib/site-origin";
import {
  ZAKAZCHIK_LINKS,
  ZAKAZCHIK_TELEGRAM_HANDLE,
  ZAKAZCHIK_TELEGRAM_URL,
} from "@/lib/zakazchik/constants";

export type LinksHubItem = {
  id: string;
  title: string;
  description: string;
  href: string;
};

export type LinksHubGroup = {
  id: string;
  title: string;
  hint?: string;
  links: LinksHubItem[];
};

function web(path: string): string {
  const origin = getWebOrigin();
  const normalized = path.startsWith("/") ? path : `/${path}`;
  return `${origin}${normalized}`;
}

/** Curated link groups for /links (QR landing). All hrefs are absolute. */
export function getLinksHubGroups(): LinksHubGroup[] {
  const L = ZAKAZCHIK_LINKS;

  return [
    {
      id: "product",
      title: "Проект",
      hint: "Сервис, исходники, материалы для сдачи кейса",
      links: [
        {
          id: "app",
          title: "TeacherFlow — сервис",
          description: "Рабочее веб-приложение: эталон, варианты, экспорт",
          href: L.app,
        },
        {
          id: "repo",
          title: "Репозиторий",
          description: "Исходный код, goldset, CI",
          href: L.repo,
        },
        {
          id: "yandex-disk",
          title: "Яндекс Диск",
          description: "Скринкаст, карточка прототипа (PDF), презентация",
          href: L.yandexDisk,
        },
        {
          id: "hackathon-checklist",
          title: "Чек-лист хакатона",
          description:
            "Критерии жюри и подтверждение реализации по каждому пункту",
          href: L.hackathonChecklist,
        },
        {
          id: "project-docs",
          title: "Проектная документация",
          description:
            "PDD, функциональная спецификация, архитектура, API, план поставки",
          href: L.projectDocs,
        },
      ],
    },
    {
      id: "jury",
      title: "Для жюри и заказчика",
      hint: "Презентация кейса, методика, планы",
      links: [
        {
          id: "zakazchik",
          title: "Страница заказчика",
          description: "Ценность, пайплайн, goldset, границы MVP",
          href: web("/zakazchik"),
        },
        {
          id: "jury-faq",
          title: "FAQ для жюри",
          description: "Шпаргалка Q&A на защиту — поиск по вопросам",
          href: web("/jury-faq.html"),
        },
        {
          id: "demo-materials",
          title: "Демо-материалы (репозиторий)",
          description:
            "TXT-методички и скриншоты эталонов для проверки методсоветника на защите",
          href: `${L.repo}/-/tree/main/demo-materials`,
        },
        {
          id: "methodical-materials",
          title: "Методматериалы — для заказчика",
          description:
            "Два контура советника: эталон до генерации и комплект после",
          href: web("/zakazchik/methodical-materials"),
        },
        {
          id: "help",
          title: "Справка для учителя",
          description: "Пошаговые инструкции с примерами экранов",
          href: web("/help"),
        },
        {
          id: "pipeline",
          title: "Цепочка генерации",
          description: "Анализ → генерация → проверки → судьи → repair",
          href: web("/zakazchik/pipeline"),
        },
        {
          id: "methodology",
          title: "Методология контроля сложности",
          description: "Профиль 5 осей, три судьи, эталонный набор",
          href: web("/zakazchik/mat-methodology"),
        },
        {
          id: "roadmap",
          title: "План развития продукта",
          description: "Что уже в MVP и этапы после пилота в школе",
          href: web("/zakazchik/mat-roadmap"),
        },
        {
          id: "prototype",
          title: "Карточка прототипа",
          description: "Краткое описание идеи для сдачи кейса",
          href: web("/zakazchik/mat-prototype"),
        },
        {
          id: "production",
          title: "Промышленная эксплуатация",
          description: "Масштаб, безопасность, пилот, API для партнёров",
          href: web("/zakazchik/mat-production"),
        },
      ],
    },
    {
      id: "tech",
      title: "Техническое",
      hint: "API, руководство разработчика, проверки",
      links: [
        {
          id: "api",
          title: "API (корень)",
          description: "Краткое описание платформы и ссылки на документацию",
          href: L.api,
        },
        {
          id: "api-docs",
          title: "Документация API (Swagger)",
          description: "Интерактивные эндпоинты для интеграторов",
          href: L.apiDocs,
        },
        {
          id: "api-openapi",
          title: "OpenAPI (JSON)",
          description: "Схема для генерации клиентов",
          href: L.apiOpenApi,
        },
        {
          id: "health",
          title: "Проверка доступности API",
          description: "Liveness и readiness (healthz / readyz)",
          href: `${L.api}/healthz`,
        },
        {
          id: "dev-handbook",
          title: "Руководство разработчика",
          description:
            "Архитектура, backend, frontend, пайплайн, БД, тесты, деплой",
          href: L.devHandbook,
        },
      ],
    },
    {
      id: "contact",
      title: "Контакт",
      links: [
        {
          id: "telegram",
          title: "Telegram",
          description: `Автор проекта · ${ZAKAZCHIK_TELEGRAM_HANDLE}`,
          href: ZAKAZCHIK_TELEGRAM_URL,
        },
      ],
    },
  ];
}
