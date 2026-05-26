import {
  ArrowUpRight,
  BookOpen,
  Code2,
  ExternalLink,
  GraduationCap,
  Layers,
  MessageCircle,
} from "lucide-react";
import type { LucideIcon } from "lucide-react";

import { SiteLogo } from "@/components/brand/site-logo";
import { AppPage, AppPageContainer } from "@/components/layout/app-page";
import { SitePublicFooter } from "@/components/layout/site-public-footer";
import type { LinksHubGroup, LinksHubItem } from "@/lib/links-hub";
import { getLinksHubGroups } from "@/lib/links-hub";
import { cn } from "@/lib/utils";

const GROUP_ICONS: Record<string, LucideIcon> = {
  product: GraduationCap,
  jury: BookOpen,
  tech: Code2,
  contact: MessageCircle,
};

function LinkRow({ item }: { item: LinksHubItem }) {
  return (
    <li>
      <a
        href={item.href}
        target="_blank"
        rel="noopener noreferrer"
        className={cn(
          "group flex items-start gap-4 rounded-lg border border-border bg-card p-4",
          "transition-colors hover:border-primary/40 hover:bg-muted/30",
          "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring",
        )}
      >
        <div className="min-w-0 flex-1">
          <p className="font-semibold text-foreground group-hover:text-primary">
            {item.title}
          </p>
          <p className="mt-1 text-sm leading-relaxed text-muted-foreground">
            {item.description}
          </p>
          <p className="mt-2 truncate font-mono text-xs text-muted-foreground/80">
            {item.href.replace(/^https?:\/\//, "")}
          </p>
        </div>
        <span
          className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-md border border-border bg-background text-muted-foreground transition-colors group-hover:border-primary/30 group-hover:text-primary"
          aria-hidden
        >
          <ArrowUpRight className="h-4 w-4" />
        </span>
      </a>
    </li>
  );
}

function LinkGroup({ group }: { group: LinksHubGroup }) {
  const Icon = GROUP_ICONS[group.id] ?? Layers;

  return (
    <section aria-labelledby={`links-group-${group.id}`}>
      <div className="flex items-start gap-3">
        <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg border border-border bg-muted/40 text-primary">
          <Icon className="h-5 w-5" aria-hidden />
        </div>
        <div className="min-w-0 flex-1">
          <h2
            id={`links-group-${group.id}`}
            className="text-lg font-semibold tracking-tight"
          >
            {group.title}
          </h2>
          {group.hint ? (
            <p className="mt-1 text-sm text-muted-foreground">{group.hint}</p>
          ) : null}
        </div>
      </div>
      <ul className="mt-4 space-y-3">
        {group.links.map((item) => (
          <LinkRow key={item.id} item={item} />
        ))}
      </ul>
    </section>
  );
}

export function LinksHubPage() {
  const groups = getLinksHubGroups();
  const linkCount = groups.reduce((n, g) => n + g.links.length, 0);

  return (
    <AppPage className="flex min-h-screen flex-col">
      <AppPageContainer className="flex-1 py-10 sm:py-14">
        <header className="text-center">
          <div className="flex justify-center">
            <SiteLogo priority />
          </div>
          <p className="mt-6 text-xs font-medium uppercase tracking-wide text-primary">
            Кейс 4 · ИИ для образования
          </p>
          <h1 className="mt-2 text-3xl font-bold tracking-tight sm:text-4xl">
            Материалы проекта
          </h1>
          <p className="mx-auto mt-4 max-w-xl text-base leading-relaxed text-muted-foreground">
            Единая точка входа с презентации и QR-кода: сервис, документация для
            заказчика, API и репозиторий. Все ссылки открываются в новой вкладке —
            эта страница остаётся открытой.
          </p>
          <p className="mt-4 inline-flex items-center gap-2 rounded-full border border-border bg-muted/30 px-3 py-1.5 text-xs text-muted-foreground">
            <ExternalLink className="h-3.5 w-3.5 shrink-0" aria-hidden />
            {linkCount} ссылок · новая вкладка
          </p>
        </header>

        <div className="mt-12 space-y-12">
          {groups.map((group) => (
            <LinkGroup key={group.id} group={group} />
          ))}
        </div>
      </AppPageContainer>

      <SitePublicFooter showCustomerLink={false} />
    </AppPage>
  );
}
