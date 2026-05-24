import { notFound } from "next/navigation";

import { ZakazchikArticleLayout } from "@/components/zakazchik/zakazchik-article-layout";
import { ZakazchikSectionBody } from "@/components/zakazchik/zakazchik-section-body";
import { ZakazchikSidebar } from "@/components/zakazchik/zakazchik-sidebar";
import { ZAKAZCHIK_BY_SLUG, ZAKAZCHIK_SLUGS } from "@/lib/zakazchik/catalog";

type PageProps = {
  params: { slug: string };
};

export function generateStaticParams() {
  return ZAKAZCHIK_SLUGS.map((slug) => ({ slug }));
}

export function generateMetadata({ params }: PageProps) {
  const section = ZAKAZCHIK_BY_SLUG[params.slug];
  if (!section) return { title: "Страница заказчика — TeacherFlow" };
  return {
    title: `${section.meta.title} — Страница заказчика`,
    description: section.meta.description,
  };
}

export default function ZakazchikSectionPage({ params }: PageProps) {
  const section = ZAKAZCHIK_BY_SLUG[params.slug];
  if (!section) notFound();

  return (
    <>
      <div className="mb-6 lg:hidden">
        <ZakazchikSidebar />
      </div>
      <ZakazchikArticleLayout section={section}>
        <ZakazchikSectionBody section={section} />
      </ZakazchikArticleLayout>
    </>
  );
}
