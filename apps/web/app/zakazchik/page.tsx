import Link from "next/link";

import { ZakazchikFooter } from "@/components/zakazchik/zakazchik-footer";
import { ZakazchikSearch } from "@/components/zakazchik/zakazchik-search";
import { ZakazchikSidebar } from "@/components/zakazchik/zakazchik-sidebar";
import { ZAKAZCHIK_ARTICLES } from "@/lib/zakazchik/catalog";
import { countZakazchikFaq } from "@/lib/zakazchik/search";

const PERSONA_CARDS = [
  {
    title: "Открытие и ценность",
    href: "/zakazchik/problem-value",
    hint: "Боль учителя, one-liner, для кого MVP",
  },
  {
    title: "Live-демо",
    href: "/zakazchik/solution-demo",
    hint: "Путь от эталона до PDF и класса",
  },
  {
    title: "Методология",
    href: "/zakazchik/methodology",
    hint: "Профиль, судьи, gold-set",
  },
  {
    title: "Формулировки",
    href: "/zakazchik/sound-bites",
    hint: "4 фразы для защиты",
  },
] as const;

export default function ZakazchikHubPage() {
  const topicCount = countZakazchikFaq();

  return (
    <div className="max-w-3xl">
      <p className="text-xs font-medium uppercase tracking-wide text-primary">
        Проактивная защита
      </p>
      <h1 className="mt-2 text-3xl font-bold tracking-tight">Страница заказчика</h1>
      <p className="mt-3 text-lg text-muted-foreground">
        Только темы из Части II документа подготовки к жюри — то, что мы рассказываем
        сами в презентации и скринкасте, с развёрнутыми ответами на типичные возражения.
        Сверено с фактическим кодом MVP.
      </p>

      <div className="mt-6 rounded-lg border border-border bg-muted/20 px-4 py-3 text-sm text-muted-foreground">
        <span className="font-medium text-foreground">{topicCount}</span> тем
        в{" "}
        <span className="font-medium text-foreground">{ZAKAZCHIK_ARTICLES.length}</span>{" "}
        разделах (A–I). Часть I — чеклист вопросов жюри — в{" "}
        <code className="rounded bg-muted px-1 text-xs">docs/jury-prep-questions.md</code>
        , не дублируется здесь.
      </div>

      <div className="mt-8 lg:hidden">
        <ZakazchikSidebar />
      </div>

      <div className="mt-8">
        <ZakazchikSearch />
      </div>

      <section className="mt-10">
        <h2 className="text-xl font-semibold">С чего начать на защите</h2>
        <div className="mt-4 grid gap-3 sm:grid-cols-2">
          {PERSONA_CARDS.map((card) => (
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
        <h2 className="text-xl font-semibold">Все разделы (A–I)</h2>
        <ul className="mt-4 grid gap-3 sm:grid-cols-2">
          {ZAKAZCHIK_ARTICLES.map((article) => (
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

      <section className="mt-10 rounded-lg border border-amber-200/80 bg-amber-50/80 p-4 text-sm text-amber-950 dark:border-amber-900/50 dark:bg-amber-950/30 dark:text-amber-100">
        <p className="font-medium">Говорим ограничения сами</p>
        <p className="mt-2">
          Раздел{" "}
          <Link
            href="/zakazchik/organizers-limits"
            className="underline hover:no-underline"
          >
            «Организаторы и ограничения»
          </Link>{" "}
          — KaTeX уже в MVP, но без 50 интервью и без IRT. Лучше проговорить до
          жёстких вопросов.
        </p>
      </section>

      <ZakazchikFooter />
    </div>
  );
}
