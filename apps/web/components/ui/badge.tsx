import * as React from "react";
import { cn } from "@/lib/utils";

type Tone = "success" | "warn" | "error" | "neutral";

interface BadgeProps extends React.HTMLAttributes<HTMLSpanElement> {
  tone?: Tone;
}

const TONE_CLASSES: Record<Tone, string> = {
  success:
    "bg-[hsl(var(--verdict-pass-bg))] text-[hsl(var(--verdict-pass))] ring-[hsl(var(--verdict-pass)/0.25)]",
  warn:
    "bg-[hsl(var(--verdict-warn-bg))] text-[hsl(var(--verdict-warn))] ring-[hsl(var(--verdict-warn)/0.25)]",
  error:
    "bg-[hsl(var(--verdict-error-bg))] text-[hsl(var(--verdict-error))] ring-[hsl(var(--verdict-error)/0.25)]",
  neutral: "bg-secondary text-secondary-foreground ring-border",
};

export function Badge({
  tone = "neutral",
  className,
  ...props
}: BadgeProps) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-medium ring-1 ring-inset",
        TONE_CLASSES[tone],
        className
      )}
      {...props}
    />
  );
}
