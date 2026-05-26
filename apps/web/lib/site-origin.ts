/** Public web origin for absolute links (QR hub, share chrome). */
export function getWebOrigin(): string {
  const fromEnv = process.env.NEXT_PUBLIC_WEB_URL?.replace(/\/$/, "");
  if (fromEnv) return fromEnv;
  return "https://teacherflow.ru";
}
