"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

import { ZAKAZCHIK_ARTICLES } from "@/lib/zakazchik/catalog";
import { cn } from "@/lib/utils";

export function ZakazchikSidebar() {
  const pathname = usePathname();

  return (
    <nav aria-label="Разделы страницы заказчика" className="space-y-1">
      <Link
        href="/zakazchik"
        className={cn(
          "block rounded-md px-3 py-2 text-sm transition-colors",
          pathname === "/zakazchik"
            ? "bg-primary/10 font-medium text-primary"
            : "text-muted-foreground hover:bg-muted/60 hover:text-foreground",
        )}
      >
        О проекте
      </Link>
      <ul className="space-y-0.5 border-t border-border pt-3">
        {ZAKAZCHIK_ARTICLES.map((article) => {
          const href = `/zakazchik/${article.slug}`;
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
