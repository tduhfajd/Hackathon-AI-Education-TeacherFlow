import { notFound } from "next/navigation";

import { HelpArticleLayout } from "@/components/help/help-article-layout";
import { HelpSidebar } from "@/components/help/help-sidebar";
import { HelpArticleBody } from "@/lib/help/article-body";
import { HELP_BY_SLUG, HELP_SLUGS } from "@/lib/help/catalog";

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

export default function HelpArticlePage({ params }: PageProps) {
  const meta = HELP_BY_SLUG[params.slug];
  if (!meta) notFound();

  return (
    <>
      <div className="mb-6 lg:hidden">
        <HelpSidebar />
      </div>
      <HelpArticleLayout meta={meta}>
        <HelpArticleBody meta={meta} />
      </HelpArticleLayout>
    </>
  );
}
