"use client";

import * as React from "react";
import { useParams } from "next/navigation";

import { SiteLogo } from "@/components/brand/site-logo";
import { AppPage, AppPageContainer } from "@/components/layout/app-page";
import { ShareSaveActions } from "@/components/share/share-save-actions";
import { HtmlContentView } from "@/components/tasks/html-content-view";
import { TaskContentView } from "@/components/tasks/task-content-view";
import {
  ApiError,
  isPublicShareCard,
  share as shareApi,
  type PublicShare,
} from "@/lib/api-client";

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

  if (isPublicShareCard(data)) {
    return (
      <AppPage>
        <style>{`
          @media print {
            .share-actions,
            .share-site-logo,
            .share-footer {
              display: none !important;
            }
            .share-card {
              border: none !important;
              padding: 0 !important;
              box-shadow: none !important;
            }
          }
        `}</style>
        <AppPageContainer className="max-w-3xl py-10">
          <div className="share-site-logo">
            <SiteLogo />
          </div>
          <p className="mt-4 text-xs uppercase tracking-wide text-muted-foreground">
            Задание для самостоятельной работы
          </p>
          <h1 className="mt-2 text-2xl font-semibold tracking-tight">
            {data.title}
          </h1>
          <p className="mt-1 text-sm text-muted-foreground">
            {data.subject} · вариант {data.variant_index}
            {data.student_label ? ` · ${data.student_label}` : ""}
          </p>

          <ShareSaveActions
            slug={slug}
            title={data.title}
            variantIndex={data.variant_index}
          />

          <section className="share-card mt-8 rounded-lg border bg-card p-6">
            <div>
              {data.content_html ? (
                <HtmlContentView html={data.content_html} />
              ) : (
                <TaskContentView text={data.content} />
              )}
            </div>
          </section>

          <p className="share-footer mt-10 text-center text-xs text-muted-foreground">
            TeacherFlow · сохраните PDF или распечатайте для работы
          </p>
        </AppPageContainer>
      </AppPage>
    );
  }

  return (
    <AppPage>
      <style>{`
        @media print {
          .share-actions,
          .share-site-logo,
          .share-footer {
            display: none !important;
          }
        }
      `}</style>
      <AppPageContainer className="max-w-3xl py-10">
        <div className="share-site-logo">
          <SiteLogo />
        </div>
        <p className="mt-4 rounded-md border border-amber-200 bg-amber-50 px-3 py-2 text-sm text-amber-950">
          {data.deprecated_notice}
        </p>
        <h1 className="mt-4 text-2xl font-semibold tracking-tight">
          {data.title}
        </h1>
        <p className="mt-1 text-sm text-muted-foreground">{data.subject}</p>

        <ShareSaveActions slug={slug} title={data.title} />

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
            </section>
          ))}
        </div>

        <p className="share-footer mt-10 text-center text-xs text-muted-foreground">
          Просмотров: {data.view_count} · сохраните PDF для работы
        </p>
      </AppPageContainer>
    </AppPage>
  );
}
