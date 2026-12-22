import { NextResponse } from "next/server";
import { clearSession, isCrossSite } from "@/lib/auth/session";

export async function POST(request: Request) {
  if (isCrossSite(request)) return NextResponse.json({ detail: "Forbidden" }, { status: 403 });
  const response = NextResponse.json({ ok: true });
  clearSession(response);
  return response;
}
