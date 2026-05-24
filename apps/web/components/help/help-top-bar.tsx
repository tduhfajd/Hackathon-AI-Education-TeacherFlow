import Link from "next/link";

import { SiteLogo } from "@/components/brand/site-logo";
import { Button } from "@/components/ui/button";

/** Public help chrome — no auth required. */
export function HelpTopBar() {
  return (
    <header className="border-b border-border bg-background">
      <div className="container mx-auto flex flex-wrap items-center justify-between gap-4 px-6 py-4">
        <SiteLogo href="/help" priority />
        <div className="flex items-center gap-2">
          <Link href="/login">
            <Button variant="ghost" size="sm">
              Войти
            </Button>
          </Link>
          <Link href="/register">
            <Button size="sm">Регистрация</Button>
          </Link>
        </div>
      </div>
    </header>
  );
}
