import type { NextResponse } from "next/server";

export const ACCESS_COOKIE = "ep_access";
export const REFRESH_COOKIE = "ep_refresh";
export const BACKEND_API = `${process.env.BACKEND_URL ?? "http://localhost:8000"}/api/v1`;

export interface TokenPair { access_token: string; refresh_token: string }

const secure = process.env.NODE_ENV === "production" && process.env.COOKIE_SECURE !== "false";
const base = { httpOnly: true, sameSite: "lax", path: "/", secure } as const;

export function setSession(response: NextResponse, tokens: TokenPair) {
  response.cookies.set(ACCESS_COOKIE, tokens.access_token, { ...base, maxAge: 60 * 30 });
  response.cookies.set(REFRESH_COOKIE, tokens.refresh_token, { ...base, maxAge: 60 * 60 * 24 * 7 });
}

export function clearSession(response: NextResponse) {
  response.cookies.delete(ACCESS_COOKIE);
  response.cookies.delete(REFRESH_COOKIE);
}

/** CSRF defence in depth (cookies are already SameSite=Lax). */
export function isCrossSite(request: Request) {
  const site = request.headers.get("sec-fetch-site");
  return site !== null && site !== "same-origin" && site !== "none";
}
