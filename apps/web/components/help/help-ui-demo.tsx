import type { ReactNode } from "react";

import { cn } from "@/lib/utils";

type HelpUiDemoProps = {
  title: string;
  caption?: string;
  children: ReactNode;
  className?: string;
  /** Allow hover/focus (e.g. beginner-mode tooltips). Default: read-only. */
  interactive?: boolean;
};

/**
 * Live product UI fragment for help articles — same components as the app,
 * usually disabled / fixed state so the page stays read-only.
 */
export function HelpUiDemo({
  title,
  caption,
  children,
  className,
  interactive = false,
}: HelpUiDemoProps) {
  return (
    <figure
      className={cn(
        "my-6 overflow-hidden rounded-lg border border-border bg-muted/30",
        className,
      )}
    >
      <figcaption className="border-b border-border bg-muted/50 px-4 py-2 text-sm font-medium text-foreground">
        {title}
      </figcaption>
      <div
        className={
          interactive
            ? "p-4"
            : "pointer-events-none p-4 [&_label]:pointer-events-none [&_button]:pointer-events-none [&_input]:pointer-events-none [&_select]:pointer-events-none [&_textarea]:pointer-events-none"
        }
      >
        {children}
      </div>
      {caption ? (
        <p className="border-t border-border px-4 py-2 text-xs text-muted-foreground">
          {caption}
        </p>
      ) : null}
    </figure>
  );
}
