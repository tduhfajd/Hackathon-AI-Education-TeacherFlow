import type { Metadata } from "next";

import { HelpShell } from "@/components/help/help-shell";

export const metadata: Metadata = {
  title: "Справка — TeacherFlow",
  description:
    "Пошаговая инструкция для учителя: эталон, варианты, экспорт и раздача классу.",
};

export default function HelpLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return <HelpShell>{children}</HelpShell>;
}
