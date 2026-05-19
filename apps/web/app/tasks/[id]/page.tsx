"use client";

import { useParams } from "next/navigation";
import Link from "next/link";

import { useAuthGuard } from "@/components/auth/use-auth-guard";
import { Button } from "@/components/ui/button";

export default function TaskDetailPage() {
  const state = useAuthGuard();
  const params = useParams();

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
      <div className="mb-6">
        <Link href="/dashboard">
          <Button variant="ghost" size="sm">
            ← Назад к списку
          </Button>
        </Link>
      </div>

      <div className="rounded-lg border bg-muted/30 p-8 text-center">
        <p className="text-sm text-muted-foreground">
          Страница задания #{params.id} появится в PR #21 (EvaluationView с
          поллингом генерации).
        </p>
      </div>
    </main>
  );
}
