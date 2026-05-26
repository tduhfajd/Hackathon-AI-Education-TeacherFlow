import Link from "next/link";

import { ZakazchikFooter } from "@/components/zakazchik/zakazchik-footer";
import { ZakazchikSearch } from "@/components/zakazchik/zakazchik-search";
import { ZakazchikSidebar } from "@/components/zakazchik/zakazchik-sidebar";
import {
  ZAKAZCHIK_ARTICLES,
  ZAKAZCHIK_MATERIALS_ARTICLE_SLUGS,
} from "@/lib/zakazchik/catalog";
import { countZakazchikFaq } from "@/lib/zakazchik/search";

const HIGHLIGHT_CARDS = [
  {
    title: "Задача и ценность",
    href: "/zakazchik/problem-value",
    hint: "Какую проблему учителя решаем и чем отличаемся от «просто нейросети»",
  },
  {
    title: "Как работает сервис",
    href: "/zakazchik/solution-demo",
    hint: "Путь от эталона до PDF, класса и ссылки для ученика",
  },
  {
    title: "Цепочка генерации",
    href: "/zakazchik/pipeline",
    hint: "Схема пайплайна, goldset, шаблон vs GigaChat",
  },
  {
    title: "Контроль качества",
    href: "/zakazchik/methodology",
    hint: "Профиль сложности, три судьи, порог 80%",
  },
  {
    title: "Материалы",
    href: "/zakazchik/materials",
    hint: "Полные статьи: прототип, методика, исследование, roadmap",
  },
  {
    title: "Ключевые тезисы",
    href: "/zakazchik/key-points",
    hint: "Четыре принципа, на которых строится решение",
  },
] as const;

const MATERIALS_CHILDREN = new Set<string>(ZAKAZCHIK_MATERIALS_ARTICLE_SLUGS);

export default function ZakazchikHubPage() {
  const topicCount = countZakazchikFaq();
  const hubArticles = ZAKAZCHIK_ARTICLES.filter((a) => !MATERIALS_CHILDREN.has(a.slug));

  return (
    <div className="max-w-3xl">
      <p className="text-xs font-medium uppercase tracking-wide text-primary">
        TeacherFlow · Кейс 4
      </p>
      <h1 className="mt-2 text-3xl font-bold tracking-tight">О проекте</h1>
      <p className="mt-3 text-lg text-muted-foreground">
        TeacherFlow — сервис для учителей: по эталонному заданию создаёт несколько
        вариантов той же сложности. Между загрузкой и PDF — прозрачная цепочка:
        анализ, генерация (шаблон или GigaChat), проверки, голосование по политикам
        и контроль через **эталонный набор (goldset)** перед каждым релизом.
        Здесь — ответы на вопросы заказчика и жюри: ценность, схема пайплайна,
        методика, технология, ограничения и планы.
      </p>

      <div className="mt-6 rounded-lg border border-border bg-muted/20 px-4 py-3 text-sm text-muted-foreground">
        Материал описывает{" "}
        <span className="font-medium text-foreground">рабочую версию</span> на{" "}
        <a
          href="https://teacherflow.ru"
          className="font-medium text-primary underline hover:no-underline"
          target="_blank"
          rel="noopener noreferrer"
        >
          teacherflow.ru
        </a>
        : {topicCount} тем в {ZAKAZCHIK_ARTICLES.length} разделах. Можно читать
        подряд или искать по ключевым словам.{" "}
        <a
          href="/links"
          className="font-medium text-primary underline hover:no-underline"
          target="_blank"
          rel="noopener noreferrer"
        >
          Все ссылки проекта
        </a>{" "}
        — одна страница для QR с презентации.
      </div>

      <div className="mt-8 lg:hidden">
        <ZakazchikSidebar />
      </div>

      <div className="mt-8">
        <ZakazchikSearch />
      </div>

      <section className="mt-10">
        <h2 className="text-xl font-semibold">С чего начать</h2>
        <div className="mt-4 grid gap-3 sm:grid-cols-2">
          {HIGHLIGHT_CARDS.map((card) => (
            <Link
              key={card.href}
              href={card.href}
              className="block rounded-lg border border-border bg-card p-4 transition-colors hover:border-primary/40 hover:bg-muted/30"
            >
              <span className="font-medium text-foreground">{card.title}</span>
              <span className="mt-1 block text-sm text-muted-foreground">
                {card.hint}
              </span>
            </Link>
          ))}
        </div>
      </section>

      <section className="mt-10">
        <h2 className="text-xl font-semibold">Все разделы</h2>
        <ul className="mt-4 grid gap-3 sm:grid-cols-2">
          {hubArticles.map((article) => (
            <li key={article.slug}>
              <Link
                href={`/zakazchik/${article.slug}`}
                className="block rounded-lg border border-border bg-card p-4 transition-colors hover:border-primary/40 hover:bg-muted/30"
              >
                <span className="font-medium text-foreground">{article.title}</span>
                <span className="mt-1 block text-sm text-muted-foreground">
                  {article.description}
                </span>
              </Link>
            </li>
          ))}
        </ul>
      </section>

      <section className="mt-10 rounded-lg border border-border bg-muted/30 p-4 text-sm">
        <p className="font-medium text-foreground">Честно о границах</p>
        <p className="mt-2 text-muted-foreground">
          В разделе{" "}
          <Link
            href="/zakazchik/organizers-limits"
            className="text-primary underline hover:no-underline"
          >
            «Границы и честные ожидания»
          </Link>{" "}
          перечислено, чего сервис пока не делает: не все предметы, нет автопроверки
          ответов учеников, нет массовых полевых интервью на этапе хакатона. Мы
          считаем важным называть это открыто — вместе с тем, что уже работает:{" "}
          <Link
            href="/zakazchik/pipeline"
            className="text-primary underline hover:no-underline"
          >
            цепочка генерации
          </Link>{" "}
          с гибридом шаблона и модели, goldset (около 50 сцен и 9 антипримеров,
          порог 80% на CI), формулы в PDF, два режима «быстро / строго».
        </p>
      </section>

      <ZakazchikFooter />
    </div>
  );
}
