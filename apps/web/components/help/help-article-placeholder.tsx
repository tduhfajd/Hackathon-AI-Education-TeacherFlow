import Link from "next/link";

import type { HelpArticleMeta } from "@/lib/help/catalog";

export function HelpArticlePlaceholder({ meta }: { meta: HelpArticleMeta }) {
  return (
    <>
      <p>
        Раздел <strong>«{meta.title}»</strong> мы дописываем — скоро здесь будет
        пошаговая инструкция с живыми фрагментами интерфейса (те же кнопки, что в
        приложении).
      </p>
      <p>
        Пока начни с{" "}
        <Link href="/help/start" className="text-primary hover:underline">
          «С чего начать»
        </Link>{" "}
        или напиши в Telegram, если нужна помощь прямо сейчас.
      </p>
    </>
  );
}
