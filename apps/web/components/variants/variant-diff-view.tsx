"use client";

import * as React from "react";

import ReactDiffViewer, { DiffMethod } from "react-diff-viewer-continued";

import { JudgeBadges } from "@/components/variants/judge-badges";
import type { VariantSet } from "@/lib/api-client";

interface Props {
  variantSet: VariantSet;
  referenceIdx?: number;
}

export function VariantDiffView({ variantSet, referenceIdx = 0 }: Props) {
  const [compareIdx, setCompareIdx] = React.useState(
    referenceIdx === 0 ? 1 : 0
  );

  const base = variantSet.variants[referenceIdx];
  const compare = variantSet.variants[compareIdx];

  if (!base || !compare) {
    return (
      <p className="text-sm text-muted-foreground">
        Нужно минимум два варианта для сравнения.
      </p>
    );
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-3 text-sm">
        <span className="text-muted-foreground">Сравниваем:</span>
        <span className="font-medium">Вариант #{base.idx + 1}</span>
        <span className="text-muted-foreground">↔</span>
        <select
          className="rounded border bg-background px-2 py-1 text-sm"
          value={compareIdx}
          onChange={(e) => setCompareIdx(Number(e.target.value))}
        >
          {variantSet.variants.map((v, i) =>
            i !== referenceIdx ? (
              <option key={i} value={i}>
                Вариант #{v.idx + 1}
              </option>
            ) : null
          )}
        </select>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        {[base, compare].map((v) => (
          <div key={v.idx} className="space-y-2 rounded-lg border bg-card p-4">
            <p className="text-xs font-medium text-muted-foreground">
              Вариант #{v.idx + 1}
            </p>
            {v.judge_results_json && (
              <div className="flex flex-wrap gap-2">
                {v.judge_results_json.difficulty.pass && (
                  <span className="rounded-full bg-green-100 px-2 py-0.5 text-xs text-green-800">
                    ✓ Сложность сохранена
                  </span>
                )}
                {v.judge_results_json.semantic.pass && (
                  <span className="rounded-full bg-blue-100 px-2 py-0.5 text-xs text-blue-800">
                    ✓ Ответы уникальны
                  </span>
                )}
              </div>
            )}
            {v.judge_results_json && <JudgeBadges judges={v.judge_results_json} />}
          </div>
        ))}
      </div>

      <div className="overflow-hidden rounded-lg border text-xs">
        <ReactDiffViewer
          oldValue={base.content}
          newValue={compare.content}
          splitView
          compareMethod={DiffMethod.WORDS}
          leftTitle={`Вариант #${base.idx + 1}`}
          rightTitle={`Вариант #${compare.idx + 1}`}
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
