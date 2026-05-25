import { FaqAnswer } from "@/components/zakazchik/faq-answer";
import type { ZakazchikSection, ZakazchikTocItem } from "@/lib/zakazchik/types";

const H2_LINE = /^##\s+(.+)$/;

function splitArticleSections(body: string): { id: string; title: string; content: string }[] {
  const lines = body.split("\n");
  const sections: { id: string; title: string; content: string }[] = [];
  let currentTitle = "";
  let currentLines: string[] = [];
  let index = 0;

  const flush = () => {
    const content = currentLines.join("\n").trim();
    if (!currentTitle && !content) return;
    const slugBase = currentTitle || "intro";
    const id =
      slugBase
        .toLowerCase()
        .replace(/[^\p{L}\p{N}]+/gu, "-")
        .replace(/^-|-$/g, "") || `section-${index}`;
    sections.push({
      id: id || `section-${index}`,
      title: currentTitle || "",
      content,
    });
    index += 1;
  };

  for (const line of lines) {
    const h2 = line.match(H2_LINE);
    if (h2) {
      flush();
      currentTitle = h2[1].trim();
      currentLines = [];
      continue;
    }
    currentLines.push(line);
  }
  flush();
  return sections;
}

export function ZakazchikArticleBody({ section }: { section: ZakazchikSection }) {
  const body = section.body?.trim() ?? "";
  if (!body) return null;

  const parts = splitArticleSections(body);

  return (
    <div className="space-y-10">
      {parts.map((part) => (
        <section
          key={part.id}
          id={part.id}
          className="scroll-mt-24 border-b border-border pb-10 last:border-0"
        >
          {part.title ? (
            <h2 className="text-xl font-semibold tracking-tight text-foreground">
              {part.title}
            </h2>
          ) : null}
          <div
            className={
              part.title
                ? "mt-4 space-y-3 text-base leading-relaxed text-muted-foreground"
                : "space-y-3 text-base leading-relaxed text-muted-foreground"
            }
          >
            <FaqAnswer answer={part.content} />
          </div>
        </section>
      ))}
    </div>
  );
}

/** Headings for in-page TOC on article pages. */
export function zakazchikArticleTocItems(section: ZakazchikSection): ZakazchikTocItem[] {
  const body = section.body?.trim() ?? "";
  if (!body) return [];
  return splitArticleSections(body)
    .filter((p) => p.title)
    .map((p) => ({ id: p.id, question: p.title }));
}
