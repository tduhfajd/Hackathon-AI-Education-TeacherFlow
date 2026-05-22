"use client";

import * as React from "react";
import { useRouter } from "next/navigation";

import { AppPage } from "@/components/layout/app-page";
import { ApiError, auth, clearToken } from "@/lib/api-client";

export default function HomePage() {
  const router = useRouter();

  React.useEffect(() => {
    let cancelled = false;
    void (async () => {
      try {
        await auth.me();
        if (!cancelled) router.replace("/dashboard");
      } catch (err) {
        if (cancelled) return;
        if (err instanceof ApiError && err.status === 401) {
          clearToken();
        }
        router.replace("/login");
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [router]);

  return (
    <AppPage className="flex items-center justify-center text-muted-foreground">
      Загрузка…
    </AppPage>
  );
}
