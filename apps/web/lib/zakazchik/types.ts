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

export type ZakazchikSection = {
  meta: ZakazchikSectionMeta;
  faq: ZakazchikFaqItem[];
};

export type ZakazchikSearchHit = {
  sectionSlug: string;
  sectionTitle: string;
  item: ZakazchikFaqItem;
};
