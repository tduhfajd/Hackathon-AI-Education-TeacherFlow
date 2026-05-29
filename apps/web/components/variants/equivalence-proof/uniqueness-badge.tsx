"use client";

import { ProductIcon } from "@/components/icons/product-icon";
import type { EvaluationModel } from "./parse-evaluation";

interface Props {
  model: EvaluationModel;
}

export function UniquenessBadge({ model }: Props) {
  if (model.allAnswersUnique) {
    return (
      <div
        className="flex items-start gap-2 rounded-md border border-[hsl(var(--verdict-pass)/0.3)] bg-[hsl(var(--verdict-pass-bg))] px-3 py-2 text-xs"
        data-testid="proof-uniqueness-ok"
      >
        <ProductIcon
          name="circle-check"
          size="sm"
          className="mt-0.5 shrink-0 text-[hsl(var(--verdict-pass))]"
        />
        <div>
          <p className="font-medium text-foreground">Все ответы различны</p>
          <p className="mt-0.5 text-foreground/75">
            Семантический судья не нашёл совпадений ответов между вариантами.
          </p>
        </div>
      </div>
    );
  }

  const summary = model.answerCollisions
    .map((c) => `вар. ${c.ids.map((i) => i + 1).join(" и ")} («${c.answer}»)`)
    .join("; ");

  return (
    <div
      className="flex items-start gap-2 rounded-md border border-[hsl(var(--verdict-warn)/0.35)] bg-card px-3 py-2 text-xs"
      data-testid="proof-uniqueness-warn"
    >
      <ProductIcon
        name="shield-check"
        size="sm"
        className="mt-0.5 shrink-0 text-[hsl(var(--verdict-warn))]"
      />
      <div>
        <p className="font-medium text-foreground">Совпадение ответов</p>
        <p className="mt-0.5 text-foreground/75">{summary}</p>
      </div>
    </div>
  );
}
