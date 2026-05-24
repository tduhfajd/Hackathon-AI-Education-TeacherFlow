import Link from "next/link";

import {
  ZAKAZCHIK_TELEGRAM_HANDLE,
  ZAKAZCHIK_TELEGRAM_URL,
} from "@/lib/zakazchik/constants";

export function ZakazchikFooter() {
  return (
    <footer className="mt-12 border-t border-border pt-8 text-sm text-muted-foreground">
      <p className="font-medium text-foreground">Нужно уточнение?</p>
      <p className="mt-2">
        Telegram{" "}
        <Link
          href={ZAKAZCHIK_TELEGRAM_URL}
          className="text-primary underline-offset-4 hover:underline"
          target="_blank"
          rel="noopener noreferrer"
        >
          {ZAKAZCHIK_TELEGRAM_HANDLE}
        </Link>
        . Для пошаговой работы в интерфейсе —{" "}
        <Link href="/help" className="text-primary hover:underline">
          справка для учителя
        </Link>
        .
      </p>
      <p className="mt-4">
        <Link href="/zakazchik" className="text-primary hover:underline">
          ← Все разделы
        </Link>
      </p>
    </footer>
  );
}
