import Link from "next/link";

import { QualityModePickerDemo } from "@/components/help/demos/quality-mode-picker-demo";
import { HelpIntro } from "@/components/help/help-intro";
import { HelpSearch } from "@/components/help/help-search";
import { HelpSidebar } from "@/components/help/help-sidebar";
import { HelpFooter } from "@/components/help/help-footer";
import { HELP_ARTICLES } from "@/lib/help/catalog";
import { HELP_PDF_PATH } from "@/lib/help/constants";

export default function HelpHubPage() {
  return (
    <div className="max-w-3xl">
      <h1 className="text-3xl font-bold tracking-tight">Справка TeacherFlow</h1>
      <p className="mt-2 text-muted-foreground">
        Инструкция для учителя — без лишних терминов, с примерами с экрана
        приложения.
      </p>

      <div className="mt-6 lg:hidden">
        <HelpSidebar />
      </div>

      <div className="mt-8">
        <HelpIntro />
      </div>

      <div className="mt-8">
        <HelpSearch />
      </div>

      <section className="mt-10">
        <h2 className="text-xl font-semibold">Разделы</h2>
        <ul className="mt-4 grid gap-3 sm:grid-cols-2">
          {HELP_ARTICLES.map((article) => (
            <li key={article.slug}>
              <Link
                href={`/help/${article.slug}`}
                className="block rounded-lg border border-border bg-card p-4 transition-colors hover:border-primary/40 hover:bg-muted/30"
              >
                <span className="font-medium text-foreground">
                  {article.title}
                </span>
                <span className="mt-1 block text-sm text-muted-foreground">
                  {article.description}
                </span>
              </Link>
            </li>
          ))}
        </ul>
      </section>

      <section className="mt-10">
        <h2 className="text-xl font-semibold">Пример с экрана приложения</h2>
        <p className="mt-2 text-sm text-muted-foreground">
          Фрагменты ниже — те же компоненты, что на странице задания. Когда мы
          меняем подписи в продукте, здесь они тоже обновляются.
        </p>
        <QualityModePickerDemo />
      </section>

      <section className="mt-8 rounded-lg border border-dashed border-border bg-muted/20 p-4 text-sm">
        <p className="font-medium text-foreground">Справка одним файлом</p>
        <p className="mt-1 text-muted-foreground">
          Все разделы одним файлом — для методиста или офлайн.{" "}
          <Link
            href={HELP_PDF_PATH}
            className="text-primary hover:underline"
            download
          >
            Скачать PDF
          </Link>
          .
        </p>
      </section>

      <HelpFooter />
    </div>
  );
}
