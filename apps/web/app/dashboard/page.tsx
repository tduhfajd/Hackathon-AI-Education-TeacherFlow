"use client";

import { LogoutButton, useAuthGuard } from "@/components/auth/use-auth-guard";

export default function DashboardPage() {
  const state = useAuthGuard();

  if (state.kind === "loading") {
    return (
      <main className="flex min-h-screen items-center justify-center text-muted-foreground">
        Загрузка…
      </main>
    );
  }
  if (state.kind === "unauthed") return null;

  return (
    <main className="container mx-auto max-w-4xl px-6 py-10">
      <header className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Рабочий стол</h1>
          <p className="mt-1 text-sm text-muted-foreground">
            {state.user.email}
          </p>
        </div>
        <LogoutButton />
      </header>
      <section className="mt-10 rounded-lg border bg-muted/30 p-6 text-sm text-muted-foreground">
        Список заданий и форма создания появятся в PR #20.
      </section>
    </main>
  );
}
