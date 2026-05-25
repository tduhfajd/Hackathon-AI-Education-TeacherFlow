import Link from "next/link";
import type { ReactNode } from "react";

import { FaqToc } from "@/components/zakazchik/faq-toc";
import { zakazchikArticleTocItems } from "@/components/zakazchik/zakazchik-article-body";
import { ZakazchikFooter } from "@/components/zakazchik/zakazchik-footer";
import type { ZakazchikSection } from "@/lib/zakazchik/types";

type ZakazchikArticleLayoutProps = {
  section: ZakazchikSection;
  children: ReactNode;
};

export function ZakazchikArticleLayout({
  section,
  children,
}: ZakazchikArticleLayoutProps) {
  const { meta, faq } = section;
  const isArticle = section.format === "article";
  const tocItems = isArticle ? zakazchikArticleTocItems(section) : faq;

  return (
    <article className="max-w-3xl">
      <nav className="mb-6 text-sm text-muted-foreground" aria-label="Хлебные крошки">
        <Link href="/zakazchik" className="hover:text-primary hover:underline">
          О проекте
        </Link>
        {isArticle && meta.slug !== "materials" ? (
          <>
            <span className="mx-2">/</span>
            <Link
              href="/zakazchik/materials"
              className="hover:text-primary hover:underline"
            >
              Материалы
            </Link>
          </>
        ) : null}
        <span className="mx-2">/</span>
        <span className="text-foreground">{meta.title}</span>
      </nav>

      <header className="mb-8">
        <h1 className="text-3xl font-bold tracking-tight text-foreground">
          {meta.title}
        </h1>
        <p className="mt-3 text-lg text-muted-foreground">{meta.description}</p>
        {!isArticle ? (
          <p className="mt-2 text-sm text-muted-foreground">
            {faq.length} {faq.length === 1 ? "тема" : faq.length < 5 ? "темы" : "тем"} в разделе
          </p>
        ) : null}
      </header>

      {tocItems.length > 0 ? (
        <FaqToc items={tocItems} className="mb-8 lg:hidden" />
      ) : null}

      <div className="lg:grid lg:grid-cols-[minmax(0,1fr)_14rem] lg:gap-10">
        <div className="min-w-0 space-y-0">{children}</div>
        <aside className="hidden lg:block">
          {tocItems.length > 0 ? (
            <div className="sticky top-8">
              <FaqToc items={tocItems} />
            </div>
          ) : null}
        </aside>
      </div>

      <ZakazchikFooter />
    </article>
  );
}
