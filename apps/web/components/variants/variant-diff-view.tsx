"use client";

import * as React from "react";

import ReactDiffViewer, { DiffMethod } from "react-diff-viewer-continued";

import { ProductIcon } from "@/components/icons/product-icon";
import { JudgeBadges } from "@/components/variants/judge-badges";
import type { VariantSet } from "@/lib/api-client";

interface Props {
  variantSet: VariantSet;
  /** Teacher's reference worksheet — left side of the diff. */
  referenceText: string;
}

export function VariantDiffView({ variantSet, referenceText }: Props) {
  const [compareIdx, setCompareIdx] = React.useState(0);

  const compare = variantSet.variants[compareIdx];

  if (!compare) {
    return (
      <p className="text-sm text-muted-foreground">
        Нет вариантов для сравнения с эталоном.
      </p>
    );
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-3 text-sm">
        <span className="text-muted-foreground">Эталон ↔</span>
        <select
          className="rounded border bg-background px-2 py-1 text-sm"
          value={compareIdx}
          onChange={(e) => setCompareIdx(Number(e.target.value))}
          aria-label="Вариант для сравнения"
        >
          {variantSet.variants.map((v, i) => (
            <option key={v.idx} value={i}>
              Вариант #{v.idx + 1}
              {v.is_locked_by_user ? " (правка учителя)" : ""}
            </option>
          ))}
        </select>
      </div>

      <div className="rounded-lg border border-border bg-card p-4 space-y-2">
        <p className="text-xs font-medium text-muted-foreground">
          Вариант #{compare.idx + 1}
          {compare.is_locked_by_user && (
            <span className="ml-2 text-amber-700">· отредактирован вручную</span>
          )}
        </p>
        {compare.judge_results_json?.difficulty &&
          compare.judge_results_json?.semantic && (
          <div className="flex flex-wrap gap-2">
            {compare.judge_results_json.difficulty.pass && (
              <span className="inline-flex items-center gap-1 rounded-full bg-[hsl(var(--verdict-pass-bg))] px-2 py-0.5 text-xs text-[hsl(var(--verdict-pass))]">
                <ProductIcon name="scale" size="xs" />
                Сложность сохранена
              </span>
            )}
            {compare.judge_results_json.semantic.pass && (
              <span className="inline-flex items-center gap-1 rounded-full bg-secondary px-2 py-0.5 text-xs text-foreground">
                <ProductIcon name="scan-search" size="xs" />
                Ответы уникальны
              </span>
            )}
          </div>
        )}
        {compare.judge_results_json && (
          <JudgeBadges judges={compare.judge_results_json} />
        )}
      </div>

      <p className="text-xs text-muted-foreground">
        Сравнение построчно: красный — только в эталоне, зелёный — только в
        варианте. Число в узкой колонке слева — сколько одинаковых строк
        свёрнуто; цветные квадратики — где внутри свёртки есть отличия.
      </p>

      <div className="overflow-hidden rounded-lg border border-border text-xs">
        <ReactDiffViewer
          oldValue={referenceText}
          newValue={compare.content}
          splitView
          compareMethod={DiffMethod.WORDS}
          leftTitle="Эталон"
          rightTitle={`Вариант #${compare.idx + 1}`}
          codeFoldMessageRenderer={(count) => (
            <span>
              Показать ещё {count} {foldLinesLabel(count)}
            </span>
          )}
          useDarkTheme={false}
          styles={{
            variables: {
              light: {
                diffViewerBackground: "#ffffff",
                addedBackground: "rgba(34, 197, 94, 0.1)",
                wordAddedBackground: "rgba(34, 197, 94, 0.25)",
                removedBackground: "rgba(239, 68, 68, 0.08)",
                wordRemovedBackground: "rgba(239, 68, 68, 0.2)",
                codeFoldBackground: "#f4f4f5",
                diffViewerTitleBackground: "#f4f4f5",
              },
            },
          }}
        />
      </div>
    </div>
  );
}

function foldLinesLabel(count: number): string {
  const mod10 = count % 10;
  const mod100 = count % 100;
  if (mod10 === 1 && mod100 !== 11) return "одинаковую строку";
  if (mod10 >= 2 && mod10 <= 4 && (mod100 < 12 || mod100 > 14))
    return "одинаковые строки";
  return "одинаковых строк";
}
