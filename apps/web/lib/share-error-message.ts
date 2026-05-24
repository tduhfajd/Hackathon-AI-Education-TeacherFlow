import { ApiError } from "@/lib/api-client";

const SHARE_ERROR_RU: Record<string, string> = {
  "share link not found": "Ссылка не найдена или устарела",
  "share link expired": "Срок действия ссылки истёк",
  "variant set unavailable": "Варианты ещё не готовы к раздаче",
  "share link variant missing": "Вариант по ссылке недоступен",
  "Ссылка не найдена или устарела": "Ссылка не найдена или устарела",
  "Срок действия ссылки истёк": "Срок действия ссылки истёк",
  "Варианты ещё не готовы к раздаче": "Варианты ещё не готовы к раздаче",
  "Вариант по ссылке недоступен": "Вариант по ссылке недоступен",
};

export function shareErrorMessage(err: unknown): string {
  if (err instanceof ApiError) {
    const key = err.message.trim();
    if (SHARE_ERROR_RU[key]) return SHARE_ERROR_RU[key];
    if (err.status === 404) return "Ссылка не найдена или устарела";
    if (err.status === 410) return "Срок действия ссылки истёк";
  }
  return "Не удалось открыть ссылку. Попросите учителя прислать новую.";
}
