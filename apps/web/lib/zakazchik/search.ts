import type { ZakazchikSearchHit } from "@/lib/zakazchik/types";
import { ZAKAZCHIK_SECTIONS } from "@/lib/zakazchik/sections";

function normalize(s: string): string {
  return s.toLowerCase().trim();
}

/** Client-side search across all FAQ entries and section metadata. */
export function searchZakazchik(query: string): ZakazchikSearchHit[] {
  const q = normalize(query);
  if (!q) return [];

  const hits: ZakazchikSearchHit[] = [];

  for (const section of ZAKAZCHIK_SECTIONS) {
    const sectionHaystack = [
      section.meta.title,
      section.meta.description,
      section.meta.audience ?? "",
      section.body ?? "",
      ...section.meta.keywords,
    ]
      .join(" ")
      .toLowerCase();

    if (section.format === "article" && section.body) {
      if (sectionHaystack.includes(q)) {
        hits.push({
          sectionSlug: section.meta.slug,
          sectionTitle: section.meta.title,
          item: {
            id: "article",
            question: section.meta.title,
            answer: section.meta.description,
          },
        });
      }
      continue;
    }

    if (sectionHaystack.includes(q)) {
      for (const item of section.faq) {
        hits.push({
          sectionSlug: section.meta.slug,
          sectionTitle: section.meta.title,
          item,
        });
      }
      continue;
    }

    for (const item of section.faq) {
      const haystack = [
        item.question,
        item.answer,
        ...(item.keywords ?? []),
      ]
        .join(" ")
        .toLowerCase();
      if (haystack.includes(q)) {
        hits.push({
          sectionSlug: section.meta.slug,
          sectionTitle: section.meta.title,
          item,
        });
      }
    }
  }

  return hits.slice(0, 40);
}

export function countZakazchikFaq(): number {
  return ZAKAZCHIK_SECTIONS.reduce((n, s) => {
    if (s.format === "article") return n + 1;
    return n + s.faq.length;
  }, 0);
}
