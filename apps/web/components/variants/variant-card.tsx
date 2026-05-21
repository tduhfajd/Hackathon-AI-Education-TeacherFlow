"use client";

import * as React from "react";

import { RichTextEditor } from "@/components/editor";
import { Button } from "@/components/ui/button";
import { JudgeBadges } from "@/components/variants/judge-badges";
import { RefineModal } from "@/components/variants/refine-modal";
import { variantSets, type VariantPayload } from "@/lib/api-client";

interface Props {
  variant: VariantPayload;
  variantSetId: number;
  onRegenerate?: (idx: number) => void;
  onUpdated?: () => void;
  isRegenerating?: boolean;
}

export function VariantCard({
  variant,
  variantSetId,
  onRegenerate,
  onUpdated,
  isRegenerating,
}: Props) {
  const [expanded, setExpanded] = React.useState(false);
  const [isEditing, setIsEditing] = React.useState(false);
  const [editContent, setEditContent] = React.useState(variant.content);
  const [editAnswer, setEditAnswer] = React.useState(variant.answer ?? "");
  const [saveStatus, setSaveStatus] = React.useState<
    "saved" | "saving" | "dirty"
  >("saved");
  const [showRefine, setShowRefine] = React.useState(false);
  const saveTimer = React.useRef<ReturnType<typeof setTimeout> | null>(null);

  const judges = variant.judge_results_json;

  React.useEffect(() => {
    setEditContent(variant.content);
    setEditAnswer(variant.answer ?? "");
  }, [variant.content, variant.answer]);

  const scheduleSave = React.useCallback(
    (content: string) => {
      setEditContent(content);
      setSaveStatus("dirty");
      if (saveTimer.current) clearTimeout(saveTimer.current);
      saveTimer.current = setTimeout(async () => {
        setSaveStatus("saving");
        try {
          await variantSets.patchContent(variantSetId, variant.idx, {
            content,
            answer: editAnswer || undefined,
          });
          setSaveStatus("saved");
          onUpdated?.();
        } catch {
          setSaveStatus("dirty");
        }
      }, 1000);
    },
    [variantSetId, variant.idx, editAnswer, onUpdated]
  );

  const saveAnswer = async (answer: string) => {
    setEditAnswer(answer);
    setSaveStatus("saving");
    try {
      await variantSets.patchContent(variantSetId, variant.idx, {
        content: editContent,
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
      <article className="flex flex-col gap-3 rounded-lg border bg-card p-5">
        <header className="flex flex-wrap items-center justify-between gap-2">
          <h3 className="text-sm font-semibold text-muted-foreground">
            Вариант #{variant.idx + 1}
          </h3>
          <div className="flex gap-1">
            <Button
              variant="ghost"
              size="sm"
              onClick={() => setShowRefine(true)}
              disabled={isRegenerating}
            >
              Уточнить
            </Button>
            <Button
              variant="ghost"
              size="sm"
              disabled={isRegenerating || variant.is_locked_by_user}
              onClick={() => onRegenerate?.(variant.idx)}
            >
              {isRegenerating ? "Генерация…" : "Перегенерировать"}
            </Button>
          </div>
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

        {isEditing ? (
          <div className="space-y-2">
            <RichTextEditor
              value={editContent}
              onChangeText={scheduleSave}
              minHeight="100px"
              showToolbar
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
                onClick={() => setIsEditing(false)}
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
            className="group relative cursor-text whitespace-pre-wrap text-sm leading-relaxed"
            onClick={() => setIsEditing(true)}
            title="Нажмите для редактирования"
          >
            {editContent}
            <span className="absolute right-0 top-0 hidden text-xs text-muted-foreground group-hover:inline">
              ✎
            </span>
          </div>
        )}

        {!isEditing && editAnswer && (
          <p className="text-sm">
            <span className="text-muted-foreground">Ответ: </span>
            <span className="font-medium">{editAnswer}</span>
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
