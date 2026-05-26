"use client";

import { BeginnerModeProvider } from "@/lib/beginner-mode";

export function AppProviders({ children }: { children: React.ReactNode }) {
  return <BeginnerModeProvider>{children}</BeginnerModeProvider>;
}
