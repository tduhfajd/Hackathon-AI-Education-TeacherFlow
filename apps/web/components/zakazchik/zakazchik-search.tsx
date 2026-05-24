"use client";

import * as React from "react";
import Link from "next/link";

import { Input } from "@/components/ui/input";
import { searchZakazchik } from "@/lib/zakazchik/search";

export function ZakazchikSearch({ className }: { className?: string }) {
  const [query, setQuery] = React.useState("");
  const results = React.useMemo(() => searchZakazchik(query), [query]);

  return (
    <div className={className}>
      <label htmlFor="zakazchik-search" className="sr-only">
        Поиск по базе заказчика
      </label>
      <Input
        id="zakazchik-search"
        type="search"
        placeholder="Поиск: сложность, GigaChat, PDF, пилот, ограничения…"
        value={query}
        onChange={(e) => setQuery(e.target.value)}
        autoComplete="off"
      />
      {query.trim() ? (
        <ul className="mt-2 max-h-80 space-y-2 overflow-y-auto rounded-md border border-border bg-card p-2">
          {results.length === 0 ? (
            <li className="px-2 py-1.5 text-sm text-muted-foreground">
              Ничего не найдено
            </li>
          ) : (
            results.map((hit) => (
              <li key={`${hit.sectionSlug}-${hit.item.id}`}>
                <Link
                  href={`/zakazchik/${hit.sectionSlug}#${hit.item.id}`}
                  className="block rounded-md px-2 py-2 text-sm hover:bg-muted/60"
                  onClick={() => setQuery("")}
                >
                  <span className="text-xs font-medium uppercase tracking-wide text-primary">
                    {hit.sectionTitle}
                  </span>
                  <span className="mt-0.5 block font-medium text-foreground">
                    {hit.item.question}
                  </span>
                  <span className="mt-1 line-clamp-2 text-xs text-muted-foreground">
                    {hit.item.answer}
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
