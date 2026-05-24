import type { Metadata } from "next";

import { ZakazchikShell } from "@/components/zakazchik/zakazchik-shell";

export const metadata: Metadata = {
  title: "Страница заказчика — TeacherFlow",
  description:
    "TeacherFlow для заказчика: ценность, методика, работа сервиса, технология и планы развития.",
  robots: { index: false, follow: false },
};

export default function ZakazchikLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return <ZakazchikShell>{children}</ZakazchikShell>;
}
