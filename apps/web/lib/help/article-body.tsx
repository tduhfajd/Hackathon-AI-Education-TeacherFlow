import type { ReactElement } from "react";

import { HelpArticlePlaceholder } from "@/components/help/help-article-placeholder";
import { HelpClassesArticle } from "@/content/help/classes-article";
import { HelpCreateTaskArticle } from "@/content/help/create-task-article";
import { HelpExportAndShareArticle } from "@/content/help/export-and-share-article";
import { HelpGenerateArticle } from "@/content/help/generate-article";
import { HelpGlossaryArticle } from "@/content/help/glossary-article";
import { HelpLibraryArticle } from "@/content/help/library-article";
import { HelpMethodicalArticle } from "@/content/help/methodical-article";
import { HelpReferenceArticle } from "@/content/help/reference-article";
import { HelpBeginnerModeArticle } from "@/content/help/beginner-mode-article";
import { HelpStartArticle } from "@/content/help/start-article";
import { HelpStatsArticle } from "@/content/help/stats-article";
import { HelpTroubleshootingArticle } from "@/content/help/troubleshooting-article";
import { HelpVariantsArticle } from "@/content/help/variants-article";
import type { HelpArticleMeta } from "@/lib/help/catalog";

const ARTICLE_BODIES: Record<string, () => ReactElement> = {
  start: () => <HelpStartArticle />,
  "beginner-mode": () => <HelpBeginnerModeArticle />,
  "create-task": () => <HelpCreateTaskArticle />,
  methodical: () => <HelpMethodicalArticle />,
  reference: () => <HelpReferenceArticle />,
  generate: () => <HelpGenerateArticle />,
  variants: () => <HelpVariantsArticle />,
  "export-and-share": () => <HelpExportAndShareArticle />,
  classes: () => <HelpClassesArticle />,
  library: () => <HelpLibraryArticle />,
  stats: () => <HelpStatsArticle />,
  troubleshooting: () => <HelpTroubleshootingArticle />,
  glossary: () => <HelpGlossaryArticle />,
};

export function HelpArticleBody({ meta }: { meta: HelpArticleMeta }) {
  const render = ARTICLE_BODIES[meta.slug];
  if (render) return render();
  return <HelpArticlePlaceholder meta={meta} />;
}
