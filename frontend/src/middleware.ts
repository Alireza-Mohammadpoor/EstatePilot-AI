import { NextResponse, type NextRequest } from "next/server";
import { REFRESH_COOKIE } from "@/lib/auth/session";

/** Optimistic redirect only; real authorization happens in the API. */
export function middleware(request: NextRequest) {
  const signedIn = request.cookies.has(REFRESH_COOKIE);
  if (!signedIn && request.nextUrl.pathname !== "/login") {
    return NextResponse.redirect(new URL("/login", request.url));
  }
  return NextResponse.next();
}

export const config = { matcher: ["/((?!api|_next|favicon.ico|robots.txt).*)"] };
