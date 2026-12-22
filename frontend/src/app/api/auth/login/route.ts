import { NextResponse } from "next/server";
import { BACKEND_API, isCrossSite, setSession, type TokenPair } from "@/lib/auth/session";

export async function POST(request: Request) {
  if (isCrossSite(request)) return NextResponse.json({ detail: "Forbidden" }, { status: 403 });
  const upstream = await fetch(`${BACKEND_API}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: await request.text(),
    cache: "no-store",
  }).catch(() => null);
  if (!upstream) return NextResponse.json({ detail: "Backend unavailable" }, { status: 502 });
  if (!upstream.ok) return NextResponse.json({ detail: "Login failed" }, { status: upstream.status });
  const response = NextResponse.json({ ok: true });
  setSession(response, (await upstream.json()) as TokenPair);
  return response;
}
