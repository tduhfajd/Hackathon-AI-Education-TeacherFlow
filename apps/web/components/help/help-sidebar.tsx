"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

import { HELP_ARTICLES } from "@/lib/help/catalog";
import { cn } from "@/lib/utils";

export function HelpSidebar() {
  const pathname = usePathname();

  return (
    <nav aria-label="Разделы справки" className="space-y-1">
      <Link
        href="/help"
        className={cn(
          "block rounded-md px-3 py-2 text-sm transition-colors",
          pathname === "/help"
            ? "bg-primary/10 font-medium text-primary"
            : "text-muted-foreground hover:bg-muted/60 hover:text-foreground",
        )}
      >
        Обзор
      </Link>
      <ul className="space-y-0.5 border-t border-border pt-3">
        {HELP_ARTICLES.map((article) => {
          const href = `/help/${article.slug}`;
          const active = pathname === href;
          return (
            <li key={article.slug}>
              <Link
                href={href}
                className={cn(
                  "block rounded-md px-3 py-2 text-sm transition-colors",
                  active
                    ? "bg-primary/10 font-medium text-primary"
                    : "text-muted-foreground hover:bg-muted/60 hover:text-foreground",
                )}
              >
                {article.title}
              </Link>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
