"use client";

import Link from "next/link";

import { useOptionalAuth } from "@/components/auth/use-auth-guard";
import { SiteLogo } from "@/components/brand/site-logo";
import { Button } from "@/components/ui/button";

export function ZakazchikTopBar() {
  const auth = useOptionalAuth();

  return (
    <header className="border-b border-border bg-background">
      <div className="container mx-auto flex flex-wrap items-center justify-between gap-4 px-6 py-4">
        <SiteLogo
          href={auth.kind === "authed" ? "/dashboard" : "https://teacherflow.ru"}
          priority
        />
        <div className="flex flex-wrap items-center gap-2">
          <Link href="/help">
            <Button variant="ghost" size="sm">
              Справка учителя
            </Button>
          </Link>
          {auth.kind === "authed" ? (
            <Link href="/dashboard">
              <Button size="sm">К приложению</Button>
            </Link>
          ) : (
            <Link href="https://teacherflow.ru">
              <Button size="sm">На сайт</Button>
            </Link>
          )}
        </div>
      </div>
    </header>
  );
}
