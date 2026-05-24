import type { ReactNode } from "react";

import { HelpFooter } from "@/components/help/help-footer";
import type { HelpArticleMeta } from "@/lib/help/catalog";

type HelpArticleLayoutProps = {
  meta: HelpArticleMeta;
  children: ReactNode;
};

/** Standard article shell: title, lead, body, footer. */
export function HelpArticleLayout({ meta, children }: HelpArticleLayoutProps) {
  return (
    <article className="max-w-3xl">
      <header className="mb-8">
        <h1 className="text-3xl font-bold tracking-tight text-foreground">
          {meta.title}
        </h1>
        <p className="mt-3 text-lg text-muted-foreground">{meta.description}</p>
      </header>
      <div className="help-prose space-y-4 text-base leading-relaxed text-foreground">
        {children}
      </div>
      <HelpFooter />
    </article>
  );
}
