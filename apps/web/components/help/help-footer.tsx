import Link from "next/link";

import { HELP_PDF_PATH, HELP_TELEGRAM_HANDLE, HELP_TELEGRAM_URL } from "@/lib/help/constants";

export function HelpFooter() {
  return (
    <footer className="mt-12 border-t border-border pt-8 text-sm text-muted-foreground">
      <p className="font-medium text-foreground">Не нашёл ответ?</p>
      <p className="mt-2">
        Напиши в Telegram{" "}
        <Link
          href={HELP_TELEGRAM_URL}
          className="text-primary underline-offset-4 hover:underline"
          target="_blank"
          rel="noopener noreferrer"
        >
          {HELP_TELEGRAM_HANDLE}
        </Link>
        — ответим по сути, без формальных тикетов.
      </p>
      <p className="mt-4">
        <Link
          href={HELP_PDF_PATH}
          className="text-primary underline-offset-4 hover:underline"
        >
          Скачать всю справку (PDF)
        </Link>
        <span className="ml-2 text-xs">— появится после сборки всех разделов</span>
      </p>
    </footer>
  );
}
