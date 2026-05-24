import { NextResponse } from "next/server";
import type { NextRequest } from "next/server";

/** share.teacherflow.ru root → public landing at /share */
export function middleware(request: NextRequest) {
  const host = (request.headers.get("host") ?? "").split(":")[0] ?? "";
  if (host.startsWith("share.") && request.nextUrl.pathname === "/") {
    return NextResponse.redirect(new URL("/share", request.url));
  }
  return NextResponse.next();
}

export const config = {
  matcher: "/",
};
