"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

import {
  ZAKAZCHIK_ARTICLES,
  ZAKAZCHIK_MATERIALS_ARTICLE_SLUGS,
} from "@/lib/zakazchik/sections";
import { cn } from "@/lib/utils";

const MATERIALS_CHILD = new Set<string>(ZAKAZCHIK_MATERIALS_ARTICLE_SLUGS);

function NavLink({ href, label, nested }: { href: string; label: string; nested?: boolean }) {
  const pathname = usePathname();
  const active = pathname === href;
  return (
    <Link
      href={href}
      className={cn(
        "block rounded-md py-2 text-sm transition-colors",
        nested ? "pl-6 pr-3" : "px-3",
        active
          ? "bg-primary/10 font-medium text-primary"
          : "text-muted-foreground hover:bg-muted/60 hover:text-foreground",
      )}
    >
      {label}
    </Link>
  );
}

export function ZakazchikSidebar() {
  const coreArticles = ZAKAZCHIK_ARTICLES.filter(
    (a) => a.slug !== "materials" && !MATERIALS_CHILD.has(a.slug),
  );
  const materialsHub = ZAKAZCHIK_ARTICLES.find((a) => a.slug === "materials");
  const materialsChildren = ZAKAZCHIK_ARTICLES.filter((a) =>
    MATERIALS_CHILD.has(a.slug),
  );

  return (
    <nav aria-label="Разделы страницы заказчика" className="space-y-1">
      <NavLink href="/zakazchik" label="О проекте" />
      <ul className="space-y-0.5 border-t border-border pt-3">
        {coreArticles.map((article) => (
          <li key={article.slug}>
            <NavLink href={`/zakazchik/${article.slug}`} label={article.title} />
          </li>
        ))}
        {materialsHub ? (
          <li className="pt-2">
            <NavLink
              href="/zakazchik/materials"
              label={materialsHub.title}
            />
            <ul className="mt-0.5 space-y-0.5">
              {materialsChildren.map((article) => (
                <li key={article.slug}>
                  <NavLink
                    href={`/zakazchik/${article.slug}`}
                    label={article.title}
                    nested
                  />
                </li>
              ))}
            </ul>
          </li>
        ) : null}
      </ul>
    </nav>
  );
}
