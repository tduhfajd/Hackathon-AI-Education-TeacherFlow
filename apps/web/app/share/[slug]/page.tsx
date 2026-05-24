"use client";

import * as React from "react";
import { useParams } from "next/navigation";

import { ShareStudentChrome } from "@/components/share/share-student-chrome";
import { ShareSaveActions } from "@/components/share/share-save-actions";
import { SiteLogo } from "@/components/brand/site-logo";
import { AppPage, AppPageContainer } from "@/components/layout/app-page";
import { HtmlContentView } from "@/components/tasks/html-content-view";
import { TaskContentView } from "@/components/tasks/task-content-view";
import { subjectLabel } from "@/lib/analyzer-profile-display";
import {
  isPublicShareCard,
  share as shareApi,
  type PublicShare,
} from "@/lib/api-client";
import { shareErrorMessage } from "@/lib/share-error-message";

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
        setError(shareErrorMessage(err));
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [slug]);

  if (error) {
    return (
      <ShareStudentChrome
        title="Ссылка недоступна"
        description={
          <>
            <p className="rounded-lg border border-destructive/30 bg-destructive/10 px-4 py-3 text-destructive">
              {error}
            </p>
            <p className="mt-4">
              Проверьте, что вы скопировали ссылку целиком, или попросите учителя
              прислать новую.
            </p>
          </>
        }
      />
    );
  }

  if (data === null) {
    return (
      <AppPage className="flex items-center justify-center text-muted-foreground">
        Загрузка…
      </AppPage>
    );
  }

  const subjectDisplay = subjectLabel(data.subject);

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
            {subjectDisplay}
            {data.show_variant_number ? ` · вариант ${data.variant_index}` : ""}
            {data.student_label ? ` · ${data.student_label}` : ""}
          </p>

          <ShareSaveActions slug={slug} title={data.title} />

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
            TeacherFlow · скачайте PDF или DOCX для работы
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
        <p className="mt-1 text-sm text-muted-foreground">{subjectDisplay}</p>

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
