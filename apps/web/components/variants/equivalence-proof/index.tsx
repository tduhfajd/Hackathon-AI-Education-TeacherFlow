"use client";

import { ProductIcon } from "@/components/icons/product-icon";
import type { VariantSet } from "@/lib/api-client";
import { isFastQualityMode, variantSetQualityMode } from "@/lib/quality-mode";

import { DifficultyFingerprint } from "./difficulty-fingerprint";
import { InvariantMap } from "./invariant-map";
import { JudgeConsensus } from "./judge-consensus";
import { parseEvaluation } from "./parse-evaluation";
import { UniquenessBadge } from "./uniqueness-badge";

interface Props {
  variantSet: Pick<VariantSet, "variants" | "profile" | "quality_mode">;
}

export function EquivalenceProofPanel({ variantSet }: Props) {
  const model = parseEvaluation(variantSet);
  const fast = isFastQualityMode(variantSetQualityMode(variantSet));

  if (model.total === 0) {
    return null;
  }

  const hasProfiles = model.variants.some((v) => v.profile != null);

  return (
    <section
      data-testid="equivalence-proof"
      className="space-y-4 rounded-lg border bg-card p-4"
      aria-label="Доказательство равноценности вариантов"
    >
      <header className="flex items-start gap-3">
        <ProductIcon
          name="shield-check"
          size="md"
          className="mt-0.5 shrink-0 text-primary"
        />
        <div>
          <h2 className="text-sm font-semibold text-foreground">
            Почему эти варианты равноценны
          </h2>
          <p className="mt-0.5 text-xs text-muted-foreground">
            {fast
              ? "Быстрый режим: детерминированные проверки без LLM-судей. Для полного доказательства используйте режим «Полный»."
              : "Сводка по отпечатку сложности, уникальности ответов, инвариантам и вердиктам трёх судей."}
          </p>
        </div>
      </header>

      {hasProfiles ? (
        <DifficultyFingerprint model={model} />
      ) : (
        <p className="text-xs text-muted-foreground">
          Отпечаток по осям появится после следующей полной генерации (обновите
          набор в режиме «Полный»).
        </p>
      )}

      <div className="grid gap-2 lg:grid-cols-3">
        <UniquenessBadge model={model} />
        <InvariantMap model={model} />
        <JudgeConsensus model={model} />
      </div>
    </section>
  );
}
