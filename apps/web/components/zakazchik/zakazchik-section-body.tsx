import { ZakazchikArticleBody } from "@/components/zakazchik/zakazchik-article-body";
import { FaqItem } from "@/components/zakazchik/faq-item";
import type { ZakazchikSection } from "@/lib/zakazchik/types";

export function ZakazchikSectionBody({ section }: { section: ZakazchikSection }) {
  if (section.format === "article") {
    return <ZakazchikArticleBody section={section} />;
  }

  return (
    <>
      {section.faq.map((item) => (
        <FaqItem
          key={item.id}
          id={item.id}
          question={item.question}
          answer={item.answer}
        />
      ))}
    </>
  );
}
