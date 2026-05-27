"use client";

import { usePathname } from "next/navigation";
import type { ReactNode } from "react";

import { LogoutButton } from "@/components/auth/use-auth-guard";
import { BeginnerModeToggle } from "@/components/beginner-mode/beginner-mode-toggle";
import {
  HelpNavLinkButton,
  NavLinkButton,
} from "@/components/layout/app-shell-header";
import type { ProductIconName } from "@/lib/product-icons";

type NavKey = "dashboard" | "library" | "classes" | "stats";

const MAIN_NAV: {
  key: NavKey;
  href: string;
  label: string;
  icon: ProductIconName;
}[] = [
  { key: "dashboard", href: "/dashboard", label: "Рабочий стол", icon: "clipboard-list" },
  { key: "library", href: "/library", label: "Библиотека", icon: "library" },
  { key: "classes", href: "/classes", label: "Классы", icon: "users" },
  { key: "stats", href: "/stats", label: "Статистика", icon: "sigma" },
];

function activeNavKey(pathname: string): NavKey | null {
  if (pathname === "/dashboard" || pathname.startsWith("/tasks/")) {
    return "dashboard";
  }
  if (pathname === "/library") return "library";
  if (pathname.startsWith("/classes")) return "classes";
  if (pathname === "/stats") return "stats";
  return null;
}

type AppShellNavProps = {
  /** Extra actions before «Выйти» (e.g. «К списку» on class detail). */
  trailing?: ReactNode;
};

/** Shared top navigation for authenticated teacher pages — single horizontal row. */
export function AppShellNav({ trailing }: AppShellNavProps) {
  const pathname = usePathname();
  const active = activeNavKey(pathname);

  return (
    <nav
      aria-label="Основное меню"
      className="flex shrink-0 items-center justify-end gap-0.5"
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
      <LogoutButton variant="ghost" />
    </nav>
  );
}
