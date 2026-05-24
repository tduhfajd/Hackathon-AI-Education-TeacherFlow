import { HELP_ARTICLES, type HelpArticleMeta } from "@/lib/help/catalog";

function normalize(s: string): string {
  return s.toLowerCase().trim();
}

/** Client-side search over article metadata (MVP). */
export function searchHelpArticles(query: string): HelpArticleMeta[] {
  const q = normalize(query);
  if (!q) return [];

  return HELP_ARTICLES.filter((article) => {
    const haystack = [
      article.title,
      article.description,
      ...article.keywords,
    ]
      .join(" ")
      .toLowerCase();
    return haystack.includes(q);
  }).sort((a, b) => a.order - b.order);
}
