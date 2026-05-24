import type { ReactNode } from "react";

import { HelpSidebar } from "@/components/help/help-sidebar";
import { HelpTopBar } from "@/components/help/help-top-bar";

export function HelpShell({ children }: { children: ReactNode }) {
  return (
    <div className="min-h-screen bg-background text-foreground">
      <HelpTopBar />
      <div className="container mx-auto flex gap-10 px-6 py-10">
        <aside className="hidden w-56 shrink-0 lg:block">
          <div className="sticky top-8">
            <HelpSidebar />
          </div>
        </aside>
        <main className="min-w-0 flex-1">{children}</main>
      </div>
    </div>
  );
}
