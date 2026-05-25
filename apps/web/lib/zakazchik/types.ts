/** Customer-facing knowledge base — one topic per FAQ entry. */

export type ZakazchikFaqItem = {
  id: string;
  question: string;
  /** Plain-language answer; may include short lists. */
  answer: string;
  keywords?: string[];
};

export type ZakazchikSectionMeta = {
  slug: string;
  title: string;
  description: string;
  /** Optional internal note (not shown in UI). */
  audience?: string;
  keywords: string[];
  order: number;
};

/** `faq` — Q&A blocks; `article` — one long customer-facing page. */
export type ZakazchikSectionFormat = "faq" | "article";

export type ZakazchikSection = {
  meta: ZakazchikSectionMeta;
  format?: ZakazchikSectionFormat;
  faq: ZakazchikFaqItem[];
  /** Full article text when format is `article` (use `##` for h2). */
  body?: string;
};

export type ZakazchikTocItem = {
  id: string;
  question: string;
};

export type ZakazchikSearchHit = {
  sectionSlug: string;
  sectionTitle: string;
  item: ZakazchikFaqItem;
};
