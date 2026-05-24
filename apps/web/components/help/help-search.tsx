"use client";

import * as React from "react";
import Link from "next/link";

import { Input } from "@/components/ui/input";
import { searchHelpArticles } from "@/lib/help/search";

export function HelpSearch({ className }: { className?: string }) {
  const [query, setQuery] = React.useState("");
  const results = React.useMemo(
    () => searchHelpArticles(query),
    [query],
  );

  return (
    <div className={className}>
      <label htmlFor="help-search" className="sr-only">
        Поиск по справке
      </label>
      <Input
        id="help-search"
        type="search"
        placeholder="Поиск: PDF, класс, эталон…"
        value={query}
        onChange={(e) => setQuery(e.target.value)}
        autoComplete="off"
      />
      {query.trim() ? (
        <ul className="mt-2 space-y-1 rounded-md border border-border bg-card p-2">
          {results.length === 0 ? (
            <li className="px-2 py-1.5 text-sm text-muted-foreground">
              Ничего не найдено
            </li>
          ) : (
            results.map((article) => (
              <li key={article.slug}>
                <Link
                  href={`/help/${article.slug}`}
                  className="block rounded-md px-2 py-1.5 text-sm hover:bg-muted/60"
                  onClick={() => setQuery("")}
                >
                  <span className="font-medium text-foreground">
                    {article.title}
                  </span>
                  <span className="mt-0.5 block text-xs text-muted-foreground">
                    {article.description}
                  </span>
                </Link>
              </li>
            ))
          )}
        </ul>
      ) : null}
    </div>
  );
}
