"use client";

import Link from "next/link";
import type { ReactNode } from "react";

import { BEGINNER_HINTS } from "@/lib/beginner-hints";
import { useBeginnerMode } from "@/lib/beginner-mode";
import { cn } from "@/lib/utils";

type BeginnerHintProps = {
  hintId: keyof typeof BEGINNER_HINTS | string;
  children: ReactNode;
  /** block = full-width sections; inline = buttons and compact controls */
  layout?: "block" | "inline";
  className?: string;
};

function HelpFooter() {
  return (
    <p className="mt-2 border-t border-border pt-2 text-[11px] text-muted-foreground">
      Если остались вопросы — откройте раздел{" "}
      <Link
        href="/help"
        className="font-medium text-primary underline-offset-2 hover:underline"
      >
        Справка
      </Link>
      .
    </p>
  );
}

/**
 * Wraps a UI region: when beginner mode is on, hover/focus shows a short hint.
 */
export function BeginnerHint({
  hintId,
  children,
  layout = "block",
  className,
}: BeginnerHintProps) {
  const { enabled, hydrated } = useBeginnerMode();
  const hint = BEGINNER_HINTS[hintId];

  if (!hydrated || !enabled || !hint) {
    return <>{children}</>;
  }

  return (
    <span
      className={cn(
        "group/beginner relative",
        layout === "block" ? "block w-full" : "inline-flex max-w-full",
        className
      )}
    >
      {children}
      <span
        role="tooltip"
        className={cn(
          "pointer-events-none absolute z-50 hidden w-[min(22rem,calc(100vw-2rem))] rounded-lg border border-border bg-card p-3 text-left shadow-md",
          "group-hover/beginner:block group-focus-within/beginner:block",
          layout === "block" ? "left-0 top-full mt-1.5" : "left-0 top-full mt-1.5 sm:left-1/2 sm:-translate-x-1/2"
        )}
      >
        {hint.title ? (
          <span className="mb-1 block text-xs font-semibold text-foreground">
            {hint.title}
          </span>
        ) : null}
        <span className="block text-xs leading-relaxed text-foreground">
          {hint.body}
        </span>
        <HelpFooter />
      </span>
    </span>
  );
}
