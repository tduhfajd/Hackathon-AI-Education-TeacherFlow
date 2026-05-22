import * as React from "react";
import { cn } from "@/lib/utils";

type Tone = "success" | "warn" | "error" | "neutral";

interface BadgeProps extends React.HTMLAttributes<HTMLSpanElement> {
  tone?: Tone;
}

const TONE_CLASSES: Record<Tone, string> = {
  success: "bg-emerald-100 text-emerald-900 ring-emerald-200",
  warn: "bg-amber-100 text-amber-900 ring-amber-200",
  error: "bg-red-100 text-red-900 ring-red-200",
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
