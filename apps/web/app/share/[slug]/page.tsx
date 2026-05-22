"use client";

import * as React from "react";
import { useParams } from "next/navigation";

import { SiteLogo } from "@/components/brand/site-logo";
import { AppPage, AppPageContainer } from "@/components/layout/app-page";
import { HtmlContentView } from "@/components/tasks/html-content-view";
import { TaskContentView } from "@/components/tasks/task-content-view";
import { ApiError, share as shareApi, type PublicShare } from "@/lib/api-client";

export default function PublicSharePage() {
  const params = useParams<{ slug: string }>();
  const slug = params.slug;

  const [data, setData] = React.useState<PublicShare | null>(null);
  const [error, setError] = React.useState<string | null>(null);

  React.useEffect(() => {
    if (!slug) return;
    let cancelled = false;
    void (async () => {
      try {
        const payload = await shareApi.getPublic(slug);
        if (!cancelled) setData(payload);
      } catch (err) {
        if (cancelled) return;
        const msg =
          err instanceof ApiError
            ? err.message
            : "Ссылка недоступна или устарела.";
        setError(msg);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [slug]);

  if (error) {
    return (
      <AppPage>
        <AppPageContainer className="max-w-3xl py-16">
          <p className="rounded-lg border border-destructive/30 bg-destructive/10 px-4 py-3 text-sm text-destructive">
            {error}
          </p>
        </AppPageContainer>
      </AppPage>
    );
  }

  if (data === null) {
    return (
      <AppPage className="flex items-center justify-center text-muted-foreground">
        Загрузка…
      </AppPage>
    );
  }

  return (
    <AppPage>
      <AppPageContainer className="max-w-3xl py-10">
      <SiteLogo />
      <p className="mt-4 text-xs uppercase tracking-wide text-muted-foreground">
        Только просмотр
      </p>
      <h1 className="mt-2 text-2xl font-semibold tracking-tight">{data.title}</h1>
      <p className="mt-1 text-sm text-muted-foreground">
        {data.subject} · policy {data.policy_version}
      </p>

      <section className="mt-8 rounded-lg border bg-card p-6">
        <h2 className="text-sm font-medium uppercase tracking-wide text-muted-foreground">
          Эталон
        </h2>
        <div className="mt-3">
          {data.original_text_html ? (
            <HtmlContentView html={data.original_text_html} />
          ) : (
            <TaskContentView text={data.original_text} />
          )}
        </div>
      </section>

      <div className="mt-8 space-y-6">
        {data.variants.map((v) => (
          <section key={v.idx} className="rounded-lg border bg-card p-6">
            <h2 className="font-medium">Вариант {v.idx}</h2>
            <div className="mt-3">
              {v.content_html ? (
                <HtmlContentView html={v.content_html} />
              ) : (
                <TaskContentView text={v.content} />
              )}
            </div>
            {v.answer ? (
              <p className="mt-4 border-t pt-3 text-sm text-muted-foreground">
                <span className="font-medium text-foreground">Ответ: </span>
                {v.answer}
              </p>
            ) : null}
          </section>
        ))}
      </div>

      <p className="mt-10 text-center text-xs text-muted-foreground">
        Просмотров: {data.view_count}
      </p>
      </AppPageContainer>
    </AppPage>
  );
}
