"use client";

import * as React from "react";

import { Button } from "@/components/ui/button";
import { JudgeBadges } from "@/components/variants/judge-badges";
import type { VariantPayload } from "@/lib/api-client";

interface Props {
  variant: VariantPayload;
  onRegenerate?: (idx: number) => void;
  isRegenerating?: boolean;
}

export function VariantCard({ variant, onRegenerate, isRegenerating }: Props) {
  const [expanded, setExpanded] = React.useState(false);
  const judges = variant.judge_results_json;

  return (
    <article className="flex flex-col gap-3 rounded-lg border bg-card p-5">
      <header className="flex items-center justify-between">
        <h3 className="text-sm font-semibold text-muted-foreground">
          Вариант #{variant.idx + 1}
        </h3>
        <Button
          variant="ghost"
          size="sm"
          disabled={isRegenerating || variant.is_locked_by_user}
          onClick={() => onRegenerate?.(variant.idx)}
        >
          {isRegenerating ? "Генерация…" : "Перегенерировать"}
        </Button>
      </header>

      {isRegenerating && (
        <div className="flex items-center gap-2 rounded-md bg-muted/40 px-3 py-2 text-xs text-muted-foreground">
          <span
            aria-hidden
            className="inline-block h-2 w-2 animate-pulse rounded-full bg-primary"
          />
          Перегенерация варианта…
        </div>
      )}

      <p className="whitespace-pre-wrap text-sm leading-relaxed">
        {variant.content}
      </p>

      {variant.answer && (
        <p className="text-sm">
          <span className="text-muted-foreground">Ответ: </span>
          <span className="font-medium">{variant.answer}</span>
        </p>
      )}

      {judges && (
        <div className="space-y-3 border-t pt-3">
          <JudgeBadges judges={judges} />

          {judges.reasons.length > 0 && (
            <details
              open={expanded}
              onToggle={(e) =>
                setExpanded((e.target as HTMLDetailsElement).open)
              }
            >
              <summary className="cursor-pointer text-xs text-muted-foreground hover:text-foreground">
                {expanded ? "Свернуть детали" : "Подробнее о вердиктах"}
              </summary>
              <ul className="mt-2 list-disc space-y-1 pl-5 text-xs text-muted-foreground">
                {judges.reasons.map((reason, i) => (
                  <li key={i}>{reason}</li>
                ))}
              </ul>
            </details>
          )}
        </div>
      )}
    </article>
  );
}
