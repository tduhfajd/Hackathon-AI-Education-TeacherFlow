"use client";

import * as React from "react";

import { ProductIcon } from "@/components/icons/product-icon";
import type { EvaluationModel } from "./parse-evaluation";

interface Props {
  model: EvaluationModel;
}

export function JudgeConsensus({ model }: Props) {
  const fullConsensus = model.consensusKeep === model.total && model.total > 0;
  const [open, setOpen] = React.useState(false);

  return (
    <div
      className={
        fullConsensus
          ? "rounded-md border border-[hsl(var(--verdict-pass)/0.3)] bg-[hsl(var(--verdict-pass-bg))] px-3 py-2 text-xs"
          : "rounded-md border border-[hsl(var(--verdict-warn)/0.35)] bg-card px-3 py-2 text-xs"
      }
      data-testid="proof-consensus"
    >
      <div className="flex items-start gap-2">
        <ProductIcon
          name={fullConsensus ? "circle-check" : "shield-check"}
          size="sm"
          className={
            fullConsensus
              ? "mt-0.5 shrink-0 text-[hsl(var(--verdict-pass))]"
              : "mt-0.5 shrink-0 text-[hsl(var(--verdict-warn))]"
          }
        />
        <div className="min-w-0 flex-1">
          <p className="font-medium text-foreground">
            {fullConsensus
              ? "3 судьи согласны: сложность сохранена"
              : `Консенсус: ${model.consensusKeep} из ${model.total}`}
          </p>
          <p className="mt-0.5 text-foreground/75">
            {fullConsensus
              ? "Все варианты получили вердикт «можно принять» после проверки структуры, сложности и уникальности."
              : "Часть вариантов требует проверки — см. карточки ниже."}
          </p>
          {model.variants.some((v) => v.reasons.length > 0) ? (
            <button
              type="button"
              className="mt-1 text-left font-medium text-primary underline underline-offset-2 hover:text-primary/90"
              onClick={() => setOpen((o) => !o)}
            >
              {open ? "Скрыть пояснения" : "Подробнее по вариантам"}
            </button>
          ) : null}
        </div>
      </div>
      {open ? (
        <ul className="mt-2 space-y-1 border-t border-border/60 pt-2 text-foreground/80">
          {model.variants.map((v) =>
            v.reasons.length ? (
              <li key={v.idx}>
                <span className="font-medium">Вариант {v.idx + 1}:</span>{" "}
                {v.reasons.join(" · ")}
              </li>
            ) : null,
          )}
        </ul>
      ) : null}
    </div>
  );
}
