"use client";

import * as React from "react";
import { useRouter } from "next/navigation";

import { Button } from "@/components/ui/button";
import { ApiError, auth, clearToken, type User } from "@/lib/api-client";

type AuthState =
  | { kind: "loading" }
  | { kind: "authed"; user: User }
  | { kind: "unauthed" };

export function useAuthGuard(): AuthState {
  const router = useRouter();
  const [state, setState] = React.useState<AuthState>({ kind: "loading" });

  React.useEffect(() => {
    let cancelled = false;
    void (async () => {
      try {
        const user = await auth.me();
        if (!cancelled) setState({ kind: "authed", user });
      } catch (err) {
        if (cancelled) return;
        if (err instanceof ApiError && err.status === 401) {
          clearToken();
        }
        setState({ kind: "unauthed" });
        router.replace("/login");
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [router]);

  return state;
}

export function LogoutButton() {
  const router = useRouter();
  return (
    <Button
      variant="outline"
      size="sm"
      onClick={() => {
        clearToken();
        router.replace("/login");
      }}
    >
      Выйти
    </Button>
  );
}
