"use client";

import Link from "next/link";

import { useOptionalAuth } from "@/components/auth/use-auth-guard";
import { SiteLogo } from "@/components/brand/site-logo";
import { Button } from "@/components/ui/button";

/** Public help chrome — shows app entry when already signed in. */
export function HelpTopBar() {
  const auth = useOptionalAuth();

  return (
    <header className="border-b border-border bg-background">
      <div className="container mx-auto flex flex-wrap items-center justify-between gap-4 px-6 py-4">
        <SiteLogo
          href={auth.kind === "authed" ? "/dashboard" : "/help"}
          priority
        />
        <div className="flex items-center gap-2">
          {auth.kind === "loading" ? (
            <span className="px-2 text-sm text-muted-foreground">…</span>
          ) : auth.kind === "authed" ? (
            <>
              <span className="hidden max-w-[12rem] truncate text-sm text-muted-foreground sm:inline">
                {auth.user.email}
              </span>
              <Link href="/dashboard">
                <Button size="sm">К приложению</Button>
              </Link>
            </>
          ) : (
            <>
              <Link href="/login">
                <Button variant="ghost" size="sm">
                  Войти
                </Button>
              </Link>
              <Link href="/register">
                <Button size="sm">Регистрация</Button>
              </Link>
            </>
          )}
        </div>
      </div>
    </header>
  );
}
