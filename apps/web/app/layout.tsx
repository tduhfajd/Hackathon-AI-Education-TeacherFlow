import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "TeacherFlow",
  description: "AI-генератор N вариантов учебных заданий",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="ru">
      <body className="min-h-screen antialiased">{children}</body>
    </html>
  );
}
