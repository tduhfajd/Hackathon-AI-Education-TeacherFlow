import type { Metadata } from "next";
import { Inter } from "next/font/google";

import "katex/dist/katex.min.css";

import "./globals.css";

import { AppProviders } from "@/components/providers";

const inter = Inter({
  subsets: ["latin", "cyrillic"],
  variable: "--font-sans",
  display: "swap",
});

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
    <html lang="ru" className={inter.variable}>
      <body>
        <AppProviders>{children}</AppProviders>
      </body>
    </html>
  );
}
