"use client";

import * as React from "react";
import Link from "next/link";
import { useParams } from "next/navigation";

import { useAuthGuard } from "@/components/auth/use-auth-guard";
import { HtmlContentView } from "@/components/tasks/html-content-view";
import { TaskContentView } from "@/components/tasks/task-content-view";
import { JudgeBadges } from "@/components/variants/judge-badges";
import { tasks as tasksApi, variantSets } from "@/lib/api-client";
import { isFastQualityMode, variantSetQualityMode } from "@/lib/quality-mode";

export default function PresentModePage() {
  const authState = useAuthGuard();
  const params = useParams<{ id: string }>();
  const taskId = Number(params.id);
  const [taskTitle, setTaskTitle] = React.useState("");
  const [reference, setReference] = React.useState("");
  const [referenceHtml, setReferenceHtml] = React.useState<string | null>(null);
  const [variants, setVariants] = React.useState<
    Awaited<ReturnType<typeof variantSets.get>>["variants"]
  >([]);
  const [error, setError] = React.useState<string | null>(null);
  const [fastMode, setFastMode] = React.useState(false);

  React.useEffect(() => {
    if (authState.kind !== "authed" || !Number.isFinite(taskId)) return;
    void (async () => {
      try {
        const task = await tasksApi.get(taskId);
        setTaskTitle(task.title);
        setReference(task.original_text);
        setReferenceHtml(task.original_text_html ?? null);
        const vs = await variantSets.latestForTask(taskId);
        if (!vs || vs.status === "pending" || vs.status === "running") {
          setError("Комплект ещё не готов");
          return;
        }
        setVariants(vs.variants);
        setFastMode(isFastQualityMode(variantSetQualityMode(vs)));
      } catch {
        setError("Не удалось загрузить комплект");
      }
    })();
  }, [authState, taskId]);

  if (authState.kind === "loading") {
    return (
      <div className="flex min-h-screen items-center justify-center bg-background text-muted-foreground">
        Загрузка…
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-background text-foreground">
      <header className="sticky top-0 z-10 flex items-center justify-between border-b bg-background/95 px-6 py-3 backdrop-blur">
        <div>
          <p className="text-xs uppercase tracking-wide text-muted-foreground">
            Режим проектора
          </p>
          <h1 className="text-lg font-semibold">{taskTitle || "Задание"}</h1>
        </div>
        <Link
          href={`/tasks/${taskId}`}
          className="text-sm text-primary hover:underline"
        >
          Выйти
        </Link>
      </header>
      {error ? (
        <p className="p-8 text-destructive">{error}</p>
      ) : (
        <main className="mx-auto max-w-5xl space-y-10 p-8">
          <section>
            <h2 className="mb-3 text-sm font-semibold uppercase text-muted-foreground">
              Эталон
            </h2>
            <div className="rounded-xl border bg-card p-6 text-lg leading-relaxed">
              {referenceHtml ? (
                <HtmlContentView html={referenceHtml} />
              ) : (
                <TaskContentView text={reference} />
              )}
            </div>
          </section>
          <section className="grid gap-6 md:grid-cols-2">
            {variants.map((v) => (
              <article
                key={v.idx}
                className="rounded-xl border bg-card p-6 shadow-sm"
              >
                <h3 className="mb-3 text-base font-semibold text-muted-foreground">
                  Вариант {v.idx + 1}
                </h3>
                <div className="text-lg leading-relaxed">
                  {v.content_html ? (
                    <HtmlContentView html={v.content_html} />
                  ) : (
                    <TaskContentView text={v.content} />
                  )}
                </div>
                {v.judge_results_json ? (
                  <div className="mt-4 border-t pt-3">
                    <JudgeBadges
                      judges={v.judge_results_json}
                      fastMode={fastMode}
                    />
                  </div>
                ) : null}
              </article>
            ))}
          </section>
        </main>
      )}
    </div>
  );
}
