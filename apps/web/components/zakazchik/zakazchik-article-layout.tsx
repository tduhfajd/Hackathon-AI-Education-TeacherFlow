import Link from "next/link";
import type { ReactNode } from "react";

import { FaqToc } from "@/components/zakazchik/faq-toc";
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

  return (
    <article className="max-w-3xl">
      <nav className="mb-6 text-sm text-muted-foreground" aria-label="Хлебные крошки">
        <Link href="/zakazchik" className="hover:text-primary hover:underline">
          Страница заказчика
        </Link>
        <span className="mx-2">/</span>
        <span className="text-foreground">{meta.title}</span>
      </nav>

      <header className="mb-8">
        <h1 className="text-3xl font-bold tracking-tight text-foreground">
          {meta.title}
        </h1>
        <p className="mt-3 text-lg text-muted-foreground">{meta.description}</p>
        {meta.audience ? (
          <p className="mt-2 text-sm text-muted-foreground">
            <span className="font-medium text-foreground">Кому читать: </span>
            {meta.audience}
          </p>
        ) : null}
        <p className="mt-2 text-sm text-muted-foreground">
          {faq.length} {faq.length === 1 ? "тема" : faq.length < 5 ? "темы" : "тем"} в разделе
        </p>
      </header>

      <FaqToc items={faq} className="mb-8 lg:hidden" />

      <div className="lg:grid lg:grid-cols-[minmax(0,1fr)_14rem] lg:gap-10">
        <div className="min-w-0 space-y-0">{children}</div>
        <aside className="hidden lg:block">
          <div className="sticky top-8">
            <FaqToc items={faq} />
          </div>
        </aside>
      </div>

      <ZakazchikFooter />
    </article>
  );
}
