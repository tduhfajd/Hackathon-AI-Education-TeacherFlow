import type { ZakazchikFaqItem } from "@/lib/zakazchik/types";
import { cn } from "@/lib/utils";

type FaqTocProps = {
  items: ZakazchikFaqItem[];
  className?: string;
};

export function FaqToc({ items, className }: FaqTocProps) {
  if (items.length < 4) return null;

  return (
    <nav
      aria-label="Темы в разделе"
      className={cn(
        "rounded-lg border border-border bg-muted/20 p-4 text-sm",
        className,
      )}
    >
      <p className="font-medium text-foreground">На этой странице</p>
      <ul className="mt-2 max-h-48 space-y-1 overflow-y-auto pr-1">
        {items.map((item, index) => (
          <li key={item.id}>
            <a
              href={`#${item.id}`}
              className="text-muted-foreground underline-offset-4 hover:text-primary hover:underline"
            >
              <span className="tabular-nums text-xs text-muted-foreground/80">
                {index + 1}.{" "}
              </span>
              {item.question}
            </a>
          </li>
        ))}
      </ul>
    </nav>
  );
}
