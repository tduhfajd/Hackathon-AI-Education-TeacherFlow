import { notFound } from "next/navigation";

import { HelpArticleLayout } from "@/components/help/help-article-layout";
import { HelpArticlePlaceholder } from "@/components/help/help-article-placeholder";
import { HelpSidebar } from "@/components/help/help-sidebar";
import { HelpGenerateArticle } from "@/content/help/generate-article";
import { HelpStartArticle } from "@/content/help/start-article";
import { HELP_BY_SLUG, HELP_SLUGS, type HelpArticleMeta } from "@/lib/help/catalog";

type PageProps = {
  params: { slug: string };
};

export function generateStaticParams() {
  return HELP_SLUGS.map((slug) => ({ slug }));
}

export function generateMetadata({ params }: PageProps) {
  const meta = HELP_BY_SLUG[params.slug];
  if (!meta) return { title: "Справка — TeacherFlow" };
  return {
    title: `${meta.title} — Справка TeacherFlow`,
    description: meta.description,
  };
}

function ArticleBody({ meta }: { meta: HelpArticleMeta }) {
  if (meta.slug === "start") {
    return <HelpStartArticle />;
  }
  if (meta.slug === "generate") {
    return <HelpGenerateArticle />;
  }
  return <HelpArticlePlaceholder meta={meta} />;
}

export default function HelpArticlePage({ params }: PageProps) {
  const meta = HELP_BY_SLUG[params.slug];
  if (!meta) notFound();

  return (
    <>
      <div className="mb-6 lg:hidden">
        <HelpSidebar />
      </div>
      <HelpArticleLayout meta={meta}>
        <ArticleBody meta={meta} />
      </HelpArticleLayout>
    </>
  );
}
