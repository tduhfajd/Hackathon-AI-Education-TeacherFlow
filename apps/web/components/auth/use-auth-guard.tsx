"use client";

import * as React from "react";
import { useRouter } from "next/navigation";

import { Button } from "@/components/ui/button";
import { ApiError, auth, clearToken, type User } from "@/lib/api-client";

type AuthState =
  | { kind: "loading" }
  | { kind: "authed"; user: User }
  | { kind: "unauthed" };

export type OptionalAuthState =
  | { kind: "loading" }
  | { kind: "authed"; user: User }
  | { kind: "guest" };

/** For public pages (/help): detect session without redirecting to /login. */
export function useOptionalAuth(): OptionalAuthState {
  const [state, setState] = React.useState<OptionalAuthState>({ kind: "loading" });

  React.useEffect(() => {
    let cancelled = false;
    const token =
      typeof window !== "undefined"
        ? window.localStorage.getItem("tf_access_token")
        : null;
    if (!token) {
      setState({ kind: "guest" });
      return;
    }
    void (async () => {
      try {
        const user = await auth.me();
        if (!cancelled) setState({ kind: "authed", user });
      } catch (err) {
        if (!cancelled) {
          if (err instanceof ApiError && err.status === 401) {
            clearToken();
          }
          setState({ kind: "guest" });
        }
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  return state;
}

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

export function LogoutButton({
  variant = "outline",
}: {
  variant?: "default" | "destructive" | "outline" | "ghost";
}) {
  const router = useRouter();
  return (
    <Button
      variant={variant}
      size="sm"
      className="h-8 shrink-0 whitespace-nowrap px-2.5"
      onClick={() => {
        clearToken();
        router.replace("/login");
      }}
    >
      Выйти
    </Button>
  );
}
