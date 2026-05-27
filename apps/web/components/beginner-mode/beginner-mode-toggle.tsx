"use client";

import { ProductIcon } from "@/components/icons/product-icon";
import { BeginnerHint } from "@/components/beginner-mode/beginner-hint";
import { useBeginnerMode } from "@/lib/beginner-mode";
import { cn } from "@/lib/utils";

type BeginnerModeToggleProps = {
  className?: string;
  compact?: boolean;
  /** Inline checkbox for the app top bar (no card chrome). */
  navbar?: boolean;
};

/** Global switch — persisted in localStorage. */
export function BeginnerModeToggle({
  className,
  compact = false,
  navbar = false,
}: BeginnerModeToggleProps) {
  const { enabled, setEnabled, hydrated } = useBeginnerMode();

  if (navbar) {
    const navbarControl = (
      <label
        className={cn(
          "flex h-8 shrink-0 cursor-pointer items-center gap-1.5 rounded-md border border-border bg-card px-2.5 text-xs font-medium text-foreground transition-colors hover:bg-muted/50",
          !hydrated && "opacity-70",
          className
        )}
      >
        <input
          type="checkbox"
          className="size-3.5 shrink-0 accent-primary"
          checked={hydrated ? enabled : false}
          disabled={!hydrated}
          onChange={(e) => setEnabled(e.target.checked)}
        />
        <span className="whitespace-nowrap">Режим новичка</span>
      </label>
    );
    if (!hydrated) {
      return navbarControl;
    }
    return (
      <BeginnerHint hintId="mode-toggle" layout="inline">
        {navbarControl}
      </BeginnerHint>
    );
  }

  if (!hydrated) {
    return null;
  }

  const control = (
    <label
      className={cn(
        "flex cursor-pointer items-center gap-2 rounded-lg border border-border bg-card px-3 py-2 text-left transition-colors hover:bg-muted/30",
        compact && "py-1.5 text-xs",
        className
      )}
    >
      <input
        type="checkbox"
        className="size-4 shrink-0 accent-primary"
        checked={enabled}
        onChange={(e) => setEnabled(e.target.checked)}
        aria-describedby={compact ? undefined : "beginner-mode-desc"}
      />
      <span className="flex min-w-0 flex-col gap-0.5">
        <span className="flex items-center gap-1.5 font-medium text-foreground">
          <ProductIcon name="book-open" size="sm" className="text-primary" />
          Режим новичка
        </span>
        {!compact ? (
          <span
            id="beginner-mode-desc"
            className="text-[11px] leading-snug text-muted-foreground"
          >
            Подсказки при наведении на неочевидные элементы
          </span>
        ) : null}
      </span>
    </label>
  );

  return (
    <BeginnerHint hintId="mode-toggle" layout="inline">
      {control}
    </BeginnerHint>
  );
}
