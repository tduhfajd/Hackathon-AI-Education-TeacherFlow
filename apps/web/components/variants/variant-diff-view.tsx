"use client";

import * as React from "react";

import ReactDiffViewer, { DiffMethod } from "react-diff-viewer-continued";

import { BeginnerHint } from "@/components/beginner-mode/beginner-hint";
import { ProductIcon } from "@/components/icons/product-icon";
import { HtmlContentView } from "@/components/tasks/html-content-view";
import { JudgeBadges } from "@/components/variants/judge-badges";
import type { VariantSet } from "@/lib/api-client";
import {
  plainLineDisplayHtml,
  referenceBodyDisplayHtml,
  variantBodyDisplayHtml,
} from "@/lib/format-task-content";
import { sanitizeHtml } from "@/lib/sanitize-html";

interface Props {
  variantSet: VariantSet;
  /** Teacher's reference worksheet — left side of the diff. */
  referenceText: string;
  referenceTextHtml?: string | null;
  fastMode?: boolean;
}

export function VariantDiffView({
  variantSet,
  referenceText,
  referenceTextHtml,
  fastMode = false,
}: Props) {
  const [mode, setMode] = React.useState<"parallel" | "detail">("parallel");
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
      <div className="flex flex-wrap items-center gap-2">
        <button
          type="button"
          className={
            mode === "parallel"
              ? "rounded border border-primary bg-primary/10 px-3 py-1 text-xs font-medium"
              : "rounded border border-border px-3 py-1 text-xs text-muted-foreground"
          }
          onClick={() => setMode("parallel")}
        >
          Параллельный обзор
        </button>
        <button
          type="button"
          className={
            mode === "detail"
              ? "rounded border border-primary bg-primary/10 px-3 py-1 text-xs font-medium"
              : "rounded border border-border px-3 py-1 text-xs text-muted-foreground"
          }
          onClick={() => setMode("detail")}
        >
          Детальный diff
        </button>
      </div>

      {mode === "parallel" ? (
        <ParallelOverview
          variantSet={variantSet}
          referenceText={referenceText}
          referenceTextHtml={referenceTextHtml}
          fastMode={fastMode}
        />
      ) : (
        <DetailedDiff
          variantSet={variantSet}
          referenceText={referenceText}
          compareIdx={compareIdx}
          onCompareIdxChange={setCompareIdx}
          fastMode={fastMode}
        />
      )}
    </div>
  );
}

function ParallelOverview({
  variantSet,
  referenceText,
  referenceTextHtml,
  fastMode = false,
}: Props) {
  const referenceHtml = referenceBodyDisplayHtml(
    referenceText,
    referenceTextHtml,
  );

  return (
    <div className="space-y-3">
      <BeginnerHint hintId="parallel-overview">
        <p className="text-xs text-muted-foreground">
          На экране сразу видны эталон и все варианты. Метка показывает, сколько
          строк отличается от эталона.
        </p>
      </BeginnerHint>
      <div className="grid gap-3 lg:grid-cols-[1.1fr,2fr]">
        <section className="rounded-lg border bg-card p-3">
          <p className="mb-2 text-xs font-medium text-muted-foreground">Эталон</p>
          <div className="max-h-[36rem] overflow-auto text-xs">
            <HtmlContentView html={referenceHtml} />
          </div>
        </section>
        <section className="grid gap-3 sm:grid-cols-2">
          {variantSet.variants.map((variant) => {
            const changedLines = diffLineCount(referenceText, variant.content);
            return (
              <article key={variant.idx} className="rounded-lg border bg-card p-3">
                <div className="mb-2 flex items-center justify-between gap-2">
                  <p className="text-xs font-medium text-muted-foreground">
                    Вариант #{variant.idx + 1}
                  </p>
                  <BeginnerHint hintId="diff-changed-lines" layout="inline">
                    <span className="rounded-full bg-secondary px-2 py-0.5 text-[11px]">
                      {changedLines} изм.
                    </span>
                  </BeginnerHint>
                </div>
                {variant.judge_results_json ? (
                  <BeginnerHint hintId="variant-badges" className="mb-2 block">
                    <JudgeBadges
                      judges={variant.judge_results_json}
                      fastMode={fastMode}
                    />
                  </BeginnerHint>
                ) : null}
                <div className="max-h-72 overflow-auto text-xs">
                  <HtmlContentView
                    html={variantBodyDisplayHtml(
                      variant.content,
                      variant.content_html,
                    )}
                  />
                </div>
              </article>
            );
          })}
        </section>
      </div>
    </div>
  );
}

function DetailedDiff({
  variantSet,
  referenceText,
  compareIdx,
  onCompareIdxChange,
  fastMode = false,
}: {
  variantSet: VariantSet;
  referenceText: string;
  compareIdx: number;
  onCompareIdxChange: (idx: number) => void;
  fastMode?: boolean;
}) {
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
          onChange={(e) => onCompareIdxChange(Number(e.target.value))}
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
        {compare.judge_results_json ? (
          <BeginnerHint hintId="variant-badges">
            <JudgeBadges judges={compare.judge_results_json} fastMode={fastMode} />
          </BeginnerHint>
        ) : null}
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
          compareMethod={DiffMethod.LINES}
          disableWordDiff
          renderContent={renderDiffLineContent}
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

function diffLineCount(reference: string, candidate: string): number {
  const ref = reference.split("\n");
  const cand = candidate.split("\n");
  const maxLen = Math.max(ref.length, cand.length);
  let changed = 0;
  for (let i = 0; i < maxLen; i += 1) {
    if ((ref[i] ?? "") !== (cand[i] ?? "")) changed += 1;
  }
  return changed;
}

function foldLinesLabel(count: number): string {
  const mod10 = count % 10;
  const mod100 = count % 100;
  if (mod10 === 1 && mod100 !== 11) return "одинаковую строку";
  if (mod10 >= 2 && mod10 <= 4 && (mod100 < 12 || mod100 > 14))
    return "одинаковые строки";
  return "одинаковых строк";
}

function renderDiffLineContent(source: string): React.ReactElement {
  const html = sanitizeHtml(plainLineDisplayHtml(source));
  return (
    <span
      className="whitespace-pre-wrap font-sans leading-relaxed [&_.katex]:text-[inherit]"
      dangerouslySetInnerHTML={{ __html: html }}
    />
  );
}
