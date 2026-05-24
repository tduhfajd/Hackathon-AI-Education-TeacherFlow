import type { ReactNode } from "react";

import { SitePublicFooter } from "@/components/layout/site-public-footer";
import { ZakazchikSidebar } from "@/components/zakazchik/zakazchik-sidebar";
import { ZakazchikTopBar } from "@/components/zakazchik/zakazchik-top-bar";

export function ZakazchikShell({ children }: { children: ReactNode }) {
  return (
    <div className="flex min-h-screen flex-col bg-background text-foreground">
      <ZakazchikTopBar />
      <div className="container mx-auto flex flex-1 gap-10 px-6 py-10">
        <aside className="hidden w-60 shrink-0 lg:block">
          <div className="sticky top-8">
            <ZakazchikSidebar />
          </div>
        </aside>
        <main className="min-w-0 flex-1">{children}</main>
      </div>
      <SitePublicFooter showCustomerLink={false} />
    </div>
  );
}
