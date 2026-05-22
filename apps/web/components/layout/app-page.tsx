import type { ReactNode } from "react";

import { cn } from "@/lib/utils";

type AppPageProps = {
  children: ReactNode;
  className?: string;
  /** Centered auth/marketing layout without container width */
  centered?: boolean;
};

/**
 * Shared page shell — canvas background and horizontal padding per DESIGN.md.
 */
export function AppPage({ children, className, centered }: AppPageProps) {
  return (
    <div
      className={cn(
        "min-h-screen bg-background text-foreground",
        centered && "flex flex-col",
        className,
      )}
    >
      {children}
    </div>
  );
}

export function AppPageContainer({
  children,
  className,
  wide,
}: {
  children: ReactNode;
  className?: string;
  /** Task detail uses max-w-5xl */
  wide?: boolean;
}) {
  return (
    <div
      className={cn(
        "container mx-auto px-6 py-10",
        wide ? "max-w-5xl" : "max-w-4xl",
        className,
      )}
    >
      {children}
    </div>
  );
}
