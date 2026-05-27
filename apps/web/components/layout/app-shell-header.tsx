import Link from "next/link";
import type { ReactNode } from "react";

import { LogoutButton } from "@/components/auth/use-auth-guard";
import { SiteLogo } from "@/components/brand/site-logo";
import { ProductIcon } from "@/components/icons/product-icon";
import { Button } from "@/components/ui/button";
import type { ProductIconName } from "@/lib/product-icons";

type AppShellHeaderProps = {
  title: string;
  subtitle?: string;
  /** Nav row (`<AppShellNav />`). */
  children?: ReactNode;
};

/** Shared header for authenticated app pages (dashboard, library, …). */
export function AppShellHeader({
  title,
  subtitle,
  children,
}: AppShellHeaderProps) {
  return (
    <header className="mb-8 border-b border-border pb-8">
      <AppShellToolbar nav={children} />
      <div className="mt-6 min-w-0">
        <h1 className="text-3xl font-bold tracking-tight text-foreground">
          {title}
        </h1>
        {subtitle ? (
          <p className="mt-1.5 text-sm text-muted-foreground">{subtitle}</p>
        ) : null}
      </div>
    </header>
  );
}

/** Logo + logout on one row; full-width nav row below (no horizontal clipping). */
export function AppShellToolbar({ nav }: { nav?: ReactNode }) {
  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between gap-4">
        <SiteLogo
          href="/dashboard"
          priority
          className="inline-flex shrink-0"
        />
        <LogoutButton variant="ghost" />
      </div>
      {nav ? <div className="w-full min-w-0">{nav}</div> : null}
    </div>
  );
}

/** Logo row + nav (task detail and similar). */
export function AppShellTopBar({ children }: { children?: ReactNode }) {
  return (
    <div className="mb-6 border-b border-border pb-4">
      <AppShellToolbar nav={children} />
    </div>
  );
}

export function NavLinkButton({
  href,
  label,
  icon,
  active = false,
}: {
  href: string;
  label: string;
  icon?: ProductIconName;
  active?: boolean;
}) {
  return (
    <Link
      href={href}
      aria-current={active ? "page" : undefined}
      className="shrink-0"
    >
      <Button
        variant={active ? "outline" : "ghost"}
        size="sm"
        className="h-8 gap-1.5 px-2.5"
        aria-pressed={active}
      >
        {icon ? <ProductIcon name={icon} size="sm" /> : null}
        <span className="whitespace-nowrap">{label}</span>
      </Button>
    </Link>
  );
}

/** Link to public help center — available without extra auth. */
export function HelpNavLinkButton() {
  return <NavLinkButton href="/help" label="Справка" icon="book-open" />;
}
