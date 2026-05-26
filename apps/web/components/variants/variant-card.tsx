"use client";

import * as React from "react";

import { BeginnerHint } from "@/components/beginner-mode/beginner-hint";
import { RichTextEditor } from "@/components/editor";
import { HtmlContentView } from "@/components/tasks/html-content-view";
import {
  variantAnswerDisplayHtml,
  variantBodyDisplayHtml,
} from "@/lib/format-task-content";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { JudgeBadges } from "@/components/variants/judge-badges";
import {
  formatFailingAxesSummary,
  variantNeedsAttention,
  variantNeedsSoftReview,
} from "@/lib/variant-attention";
import { humanizeVerdictReasons } from "@/lib/verdict-reasons";
import { ModificationHistory } from "@/components/variants/modification-history";
import { RefineModal } from "@/components/variants/refine-modal";
import { ProductIcon } from "@/components/icons/product-icon";
import { downloadExportFile } from "@/lib/export-download";
import {
  isDraftVariant,
  share as shareApi,
  variantSets,
  type VariantPayload,
} from "@/lib/api-client";

interface Props {
  variant: VariantPayload;
  taskId: number;
  variantSetId: number;
  taskTitle?: string;
  onRegenerate?: (idx: number) => void;
  onDelete?: (idx: number) => void;
  onUpdated?: () => void;
  isRegenerating?: boolean;
  isDeleting?: boolean;
  canDelete?: boolean;
  /** True while judges run after progressive draft (P4-B). */
  isJudging?: boolean;
  /** When false, hide share (pipeline still judging). */
  exportReady?: boolean;
  fastMode?: boolean;
}

export function VariantCard({
  variant,
  taskId,
  variantSetId,
  taskTitle = "worksheet",
  onRegenerate,
  onDelete,
  onUpdated,
  isRegenerating,
  isDeleting = false,
  canDelete = true,
  isJudging = false,
  exportReady = true,
  fastMode = false,
}: Props) {
  const [shareBusy, setShareBusy] = React.useState(false);
  const [shareUrl, setShareUrl] = React.useState<string | null>(null);
  const [expanded, setExpanded] = React.useState(false);
  const [isEditing, setIsEditing] = React.useState(false);
  const [editContent, setEditContent] = React.useState(variant.content);
  const [editAnswer, setEditAnswer] = React.useState(variant.answer ?? "");
  const [saveStatus, setSaveStatus] = React.useState<
    "saved" | "saving" | "dirty"
  >("saved");
  const [showRefine, setShowRefine] = React.useState(false);
  const saveTimer = React.useRef<ReturnType<typeof setTimeout> | null>(null);
  const lastSavedHtml = React.useRef(variant.content_html ?? "");
  const pendingHtml = React.useRef(variant.content_html ?? "");

  const judges = variant.judge_results_json;
  const isDraft = isDraftVariant(judges);
  const needsAttention = variantNeedsAttention(judges);
  const needsSoftReview = variantNeedsSoftReview(judges);
  const attentionSummary =
    judges && (needsAttention || needsSoftReview)
      ? formatFailingAxesSummary(judges)
      : null;
  const detailReasons = judges?.reasons
    ? humanizeVerdictReasons(judges.reasons)
    : [];

  React.useEffect(() => {
    setEditContent(variant.content);
    setEditAnswer(variant.answer ?? "");
    lastSavedHtml.current = variant.content_html ?? "";
  }, [variant.content, variant.answer, variant.content_html]);

  const persistHtml = React.useCallback(
    async (html: string) => {
      const trimmed = html.trim();
      if (!trimmed || trimmed === lastSavedHtml.current) {
        setSaveStatus("saved");
        return;
      }
      setSaveStatus("saving");
      try {
        const updated = await variantSets.patchContent(variantSetId, variant.idx, {
          content_html: trimmed,
          answer: editAnswer || undefined,
        });
        lastSavedHtml.current = updated.content_html ?? trimmed;
        pendingHtml.current = lastSavedHtml.current;
        setEditContent(updated.content);
        setSaveStatus("saved");
        onUpdated?.();
      } catch {
        setSaveStatus("dirty");
      }
    },
    [variantSetId, variant.idx, editAnswer, onUpdated]
  );

  const scheduleSaveHtml = React.useCallback(
    (html: string) => {
      pendingHtml.current = html;
      setSaveStatus("dirty");
      if (saveTimer.current) clearTimeout(saveTimer.current);
      saveTimer.current = setTimeout(() => {
        void persistHtml(html);
      }, 1000);
    },
    [persistHtml]
  );

  const flushSaveHtml = React.useCallback(async () => {
    if (saveTimer.current) {
      clearTimeout(saveTimer.current);
      saveTimer.current = null;
    }
    await persistHtml(pendingHtml.current);
  }, [persistHtml]);

  const handleShare = async () => {
    setShareBusy(true);
    try {
      const link = await shareApi.createForVariant(variant.id);
      setShareUrl(link.url);
      await navigator.clipboard.writeText(link.url);
    } catch {
      setShareUrl(null);
    } finally {
      setShareBusy(false);
    }
  };

  const saveAnswer = async (answer: string) => {
    setEditAnswer(answer);
    setSaveStatus("saving");
    try {
      await variantSets.patchContent(variantSetId, variant.idx, {
        content_html: lastSavedHtml.current || undefined,
        content: lastSavedHtml.current ? undefined : editContent,
        answer: answer || undefined,
      });
      setSaveStatus("saved");
      onUpdated?.();
    } catch {
      setSaveStatus("dirty");
    }
  };

  return (
    <>
      <article
        id={`variant-${variant.idx + 1}`}
        data-needs-attention={needsAttention ? "true" : undefined}
        className={
          needsAttention
            ? "flex flex-col gap-3 rounded-lg border-2 border-[hsl(var(--surface-attention-border))] bg-[hsl(var(--surface-attention)/0.65)] p-5 shadow-sm ring-1 ring-[hsl(var(--surface-attention-border)/0.35)]"
            : needsSoftReview
              ? "flex flex-col gap-3 rounded-lg border border-[hsl(var(--verdict-warn)/0.35)] bg-card p-5"
              : "flex flex-col gap-3 rounded-lg border bg-card p-5"
        }
      >
        <header className="flex flex-wrap items-center justify-between gap-2">
          <h3 className="flex flex-wrap items-center gap-2 text-sm font-semibold text-muted-foreground">
            <span>Вариант #{variant.idx + 1}</span>
            {isDraft || isJudging ? (
              <Badge tone="neutral" className="font-normal">
                Проверяем качество…
              </Badge>
            ) : null}
            {needsAttention ? (
              <Badge tone="warn" className="font-normal">
                Требует внимания
              </Badge>
            ) : needsSoftReview ? (
              <Badge tone="neutral" className="font-normal">
                Проверьте бейджи
              </Badge>
            ) : null}
            {variant.is_locked_by_user ? (
              <span className="ml-2 font-normal text-xs text-amber-700">
                (отредактировано)
              </span>
            ) : null}
          </h3>
          <div className="flex flex-wrap gap-1">
            <BeginnerHint hintId="variant-share" layout="inline">
            <Button
              variant="ghost"
              size="sm"
              disabled={shareBusy || isJudging || !exportReady}
              onClick={() => void handleShare()}
              title="Ссылка для ученика: только это задание, без ответа"
            >
              <ProductIcon name="share-2" size="sm" className="mr-1" />
              {shareBusy ? "…" : "Поделиться"}
            </Button>
            </BeginnerHint>
            <Button
              variant="ghost"
              size="sm"
              disabled={isJudging}
              onClick={() =>
                downloadExportFile(
                  variantSets.exportPdf(variantSetId, {
                    layout: "handout",
                    include_answers: false,
                    variant_idx: variant.idx,
                  }),
                  `${taskTitle}_v${variant.idx + 1}.pdf`
                )
              }
            >
              PDF
            </Button>
            <BeginnerHint hintId="variant-refine" layout="inline">
            <Button
              variant="ghost"
              size="sm"
              onClick={() => setShowRefine(true)}
              disabled={isRegenerating || isJudging}
            >
              Уточнить
            </Button>
            </BeginnerHint>
            <BeginnerHint hintId="variant-regenerate" layout="inline">
            <Button
              variant="ghost"
              size="sm"
              disabled={isRegenerating || variant.is_locked_by_user || isJudging}
              onClick={() => onRegenerate?.(variant.idx)}
            >
              {isRegenerating ? "Генерация…" : "Перегенерировать"}
            </Button>
            </BeginnerHint>
            {canDelete && onDelete ? (
              <BeginnerHint hintId="variant-delete" layout="inline">
              <Button
                variant="ghost"
                size="sm"
                disabled={
                  isRegenerating || isDeleting || isJudging || !exportReady
                }
                className="text-destructive hover:text-destructive"
                onClick={() => {
                  if (
                    !window.confirm(
                      `Удалить вариант №${variant.idx + 1}? Останется минимум 2 варианта в наборе.`,
                    )
                  ) {
                    return;
                  }
                  onDelete(variant.idx);
                }}
              >
                {isDeleting ? "…" : "Удалить"}
              </Button>
              </BeginnerHint>
            ) : null}
          </div>
        </header>

        {shareUrl ? (
          <p className="text-xs text-muted-foreground">
            Ссылка скопирована:{" "}
            <a
              href={shareUrl}
              className="underline"
              target="_blank"
              rel="noreferrer"
            >
              открыть
            </a>
            <span className="block text-[11px]">
              Ученик увидит только этот вариант, без ответа.
            </span>
          </p>
        ) : null}

        {isRegenerating && (
          <div className="flex items-center gap-2 rounded-md bg-muted/40 px-3 py-2 text-xs text-muted-foreground">
            <span
              aria-hidden
              className="inline-block h-2 w-2 animate-pulse rounded-full bg-primary"
            />
            Перегенерация варианта…
          </div>
        )}

        {isEditing ? (
          <div className="space-y-2">
            <RichTextEditor
              value={editContent}
              valueHtml={variant.content_html}
              onChangeHtml={scheduleSaveHtml}
              minHeight="100px"
              showToolbar
              enableImageUpload
              autoFocus
            />
            <div className="flex items-center justify-between text-xs text-muted-foreground">
              <span>
                {saveStatus === "saving" && "Сохранение…"}
                {saveStatus === "saved" && "✓ Сохранено"}
                {saveStatus === "dirty" && "Изменено"}
              </span>
              <button
                type="button"
                className="text-primary hover:underline"
                onClick={() => {
                  void flushSaveHtml().finally(() => setIsEditing(false));
                }}
              >
                Готово
              </button>
            </div>
            <div className="flex items-center gap-2">
              <span className="text-xs text-muted-foreground">Ответ:</span>
              <input
                className="flex-1 rounded border bg-background px-2 py-1 text-sm"
                value={editAnswer}
                onChange={(e) => void saveAnswer(e.target.value)}
              />
            </div>
          </div>
        ) : (
          <div
            className="group relative cursor-text rounded-md border border-transparent p-2 -mx-2 hover:border-border"
            onClick={() => setIsEditing(true)}
            title="Нажмите для редактирования"
          >
            <HtmlContentView
              html={variantBodyDisplayHtml(
                variant.content,
                variant.content_html ?? lastSavedHtml.current
              )}
            />
            <span className="absolute right-2 top-2 hidden text-xs text-muted-foreground group-hover:inline">
              ✎
            </span>
          </div>
        )}

        {!isEditing && editAnswer ? (
          <div className="text-sm">
            <span className="text-muted-foreground">Ответ: </span>
            <HtmlContentView
              className="inline [&_.variant-answer]:inline [&_p]:inline [&_p]:m-0"
              html={variantAnswerDisplayHtml(editAnswer)}
            />
          </div>
        ) : null}

        {judges && !isDraft && !isJudging && judges.structural ? (
          <BeginnerHint hintId="variant-badges">
          <div className="space-y-3 border-t pt-3">
            {attentionSummary ? (
              <p className="text-sm font-medium text-amber-900">
                {attentionSummary}
              </p>
            ) : null}
            <JudgeBadges judges={judges} fastMode={fastMode} />

            {detailReasons.length > 0 && (
              <details
                open={expanded}
                onToggle={(e) =>
                  setExpanded((e.target as HTMLDetailsElement).open)
                }
              >
                <summary className="cursor-pointer text-xs text-muted-foreground hover:text-foreground">
                  {expanded ? "Свернуть" : "Что не так — подробнее"}
                </summary>
                <ul className="mt-2 list-disc space-y-1.5 pl-5 text-sm text-foreground/90">
                  {detailReasons.map((reason, i) => (
                    <li key={i}>{reason}</li>
                  ))}
                </ul>
              </details>
            )}
          </div>
          </BeginnerHint>
        ) : null}

        <ModificationHistory
          taskId={taskId}
          variantSetId={variantSetId}
          variantIdx={variant.idx}
          onRolledBack={() => onUpdated?.()}
        />
      </article>

      {showRefine && (
        <RefineModal
          variantSetId={variantSetId}
          variantIdx={variant.idx}
          onRefined={() => onUpdated?.()}
          onClose={() => setShowRefine(false)}
        />
      )}
    </>
  );
}
