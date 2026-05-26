import Link from "next/link";
import type { ReactNode } from "react";

import { SiteLogo } from "@/components/brand/site-logo";
import { ProductIcon } from "@/components/icons/product-icon";
import { Button } from "@/components/ui/button";
import type { ProductIconName } from "@/lib/product-icons";

type AppShellHeaderProps = {
  title: string;
  subtitle?: string;
  children?: ReactNode;
};

/** Shared header for authenticated app pages (dashboard, library, …). */
export function AppShellHeader({
  title,
  subtitle,
  children,
}: AppShellHeaderProps) {
  return (
    <header className="flex flex-col gap-6 border-b border-border pb-8">
      <SiteLogo href="/dashboard" priority className="inline-flex shrink-0 self-start" />
      <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
        <div className="min-w-0 shrink-0">
          <h1 className="text-3xl font-bold tracking-tight text-foreground">
            {title}
          </h1>
          {subtitle ? (
            <p className="mt-1.5 text-sm text-muted-foreground">{subtitle}</p>
          ) : null}
        </div>
        {children ? (
          <div className="flex flex-wrap items-center gap-2 lg:justify-end">
            {children}
          </div>
        ) : null}
      </div>
    </header>
  );
}

export function NavLinkButton({
  href,
  label,
  icon,
}: {
  href: string;
  label: string;
  icon?: ProductIconName;
}) {
  return (
    <Link href={href}>
      <Button variant="ghost" size="sm" className="gap-2">
        {icon ? <ProductIcon name={icon} size="sm" /> : null}
        {label}
      </Button>
    </Link>
  );
}

/** Link to public help center — available without extra auth. */
export function HelpNavLinkButton() {
  return <NavLinkButton href="/help" label="Справка" icon="book-open" />;
}
