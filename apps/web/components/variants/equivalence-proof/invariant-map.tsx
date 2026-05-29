"use client";

import { ProductIcon } from "@/components/icons/product-icon";
import type { EvaluationModel } from "./parse-evaluation";

interface Props {
  model: EvaluationModel;
}

export function InvariantMap({ model }: Props) {
  const ok = model.variants.filter((v) => v.missingInvariants.length === 0).length;
  const total = model.total;
  const allOk = ok === total && total > 0;

  return (
    <div
      className={
        allOk
          ? "flex items-start gap-2 rounded-md border border-[hsl(var(--verdict-pass)/0.3)] bg-[hsl(var(--verdict-pass-bg))] px-3 py-2 text-xs"
          : "flex items-start gap-2 rounded-md border border-[hsl(var(--verdict-warn)/0.35)] bg-card px-3 py-2 text-xs"
      }
      data-testid="proof-invariants"
    >
      <ProductIcon
        name={allOk ? "circle-check" : "shield-check"}
        size="sm"
        className={
          allOk
            ? "mt-0.5 shrink-0 text-[hsl(var(--verdict-pass))]"
            : "mt-0.5 shrink-0 text-[hsl(var(--verdict-warn))]"
        }
      />
      <div>
        <p className="font-medium text-foreground">
          {allOk
            ? "Инварианты эталона сохранены"
            : `Инварианты: ${ok} из ${total} вариантов`}
        </p>
        {!allOk ? (
          <ul className="mt-1 list-inside list-disc text-foreground/75">
            {model.variants
              .filter((v) => v.missingInvariants.length > 0)
              .map((v) => (
                <li key={v.idx}>
                  Вариант {v.idx + 1}: {v.missingInvariants.join(", ")}
                </li>
              ))}
          </ul>
        ) : (
          <p className="mt-0.5 text-foreground/75">
            Структурный судья не нашёл пропущенных обязательных элементов условия.
          </p>
        )}
      </div>
    </div>
  );
}
