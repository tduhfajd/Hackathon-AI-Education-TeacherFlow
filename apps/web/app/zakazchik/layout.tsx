import type { Metadata } from "next";

import { ZakazchikShell } from "@/components/zakazchik/zakazchik-shell";

export const metadata: Metadata = {
  title: "Страница заказчика — TeacherFlow",
  description:
    "Проактивные темы для жюри и заказчика: защита TeacherFlow (Кейс 4), сверено с MVP.",
  robots: { index: false, follow: false },
};

export default function ZakazchikLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return <ZakazchikShell>{children}</ZakazchikShell>;
}
