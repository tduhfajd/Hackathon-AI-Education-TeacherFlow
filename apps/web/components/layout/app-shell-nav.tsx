"use client";

import { usePathname } from "next/navigation";
import type { ReactNode } from "react";

import { BeginnerModeToggle } from "@/components/beginner-mode/beginner-mode-toggle";
import {
  HelpNavLinkButton,
  NavLinkButton,
} from "@/components/layout/app-shell-header";
import type { ProductIconName } from "@/lib/product-icons";

type NavKey = "dashboard" | "library" | "methodical" | "classes" | "stats";

const MAIN_NAV: {
  key: NavKey;
  href: string;
  label: string;
  icon: ProductIconName;
}[] = [
  { key: "dashboard", href: "/dashboard", label: "Рабочий стол", icon: "clipboard-list" },
  { key: "library", href: "/library", label: "Библиотека", icon: "library" },
  { key: "methodical", href: "/methodical", label: "Методматериалы", icon: "book-open" },
  { key: "classes", href: "/classes", label: "Классы", icon: "users" },
  { key: "stats", href: "/stats", label: "Статистика", icon: "sigma" },
];

function activeNavKey(pathname: string): NavKey | null {
  if (pathname === "/dashboard" || pathname.startsWith("/tasks/")) {
    return "dashboard";
  }
  if (pathname === "/library") return "library";
  if (pathname.startsWith("/methodical")) return "methodical";
  if (pathname.startsWith("/classes")) return "classes";
  if (pathname === "/stats") return "stats";
  return null;
}

type AppShellNavProps = {
  /** Extra actions at the end of the nav row (e.g. «К списку»). */
  trailing?: ReactNode;
};

/** Full-width nav row — wraps instead of clipping off-screen items. */
export function AppShellNav({ trailing }: AppShellNavProps) {
  const pathname = usePathname();
  const active = activeNavKey(pathname);

  return (
    <nav
      aria-label="Основное меню"
      className="flex w-full flex-wrap items-center gap-1"
    >
      <BeginnerModeToggle navbar />
      <HelpNavLinkButton />
      {MAIN_NAV.map((item) => (
        <NavLinkButton
          key={item.key}
          href={item.href}
          label={item.label}
          icon={item.icon}
          active={active === item.key}
        />
      ))}
      {trailing}
    </nav>
  );
}
