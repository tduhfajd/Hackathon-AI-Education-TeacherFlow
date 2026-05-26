import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Материалы проекта — TeacherFlow",
  description:
    "Ссылки на веб-приложение, страницу заказчика, справку, API, репозиторий и контакты — для презентации и QR-кода.",
  robots: { index: true, follow: true },
};

export default function LinksLayout({ children }: { children: React.ReactNode }) {
  return children;
}
