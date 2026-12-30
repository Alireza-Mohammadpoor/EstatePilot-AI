import { NextResponse, type NextRequest } from "next/server";
import {
  ACCESS_COOKIE, BACKEND_API, REFRESH_COOKIE, clearSession, isCrossSite, setSession, type TokenPair,
} from "@/lib/auth/session";

// Never expose token-issuing or machine-to-machine endpoints to the browser.
const BLOCKED = ["auth/login", "auth/refresh", "integrations"];

async function handle(request: NextRequest, context: { params: Promise<{ path: string[] }> }) {
  const { path } = await context.params;
  const target = path.map(encodeURIComponent).join("/");
  if (isCrossSite(request) || path.some((p) => p === "." || p === "..") || BLOCKED.some((b) => target.startsWith(b))) {
    return NextResponse.json({ detail: "Forbidden" }, { status: 403 });
  }
  const body = ["GET", "HEAD"].includes(request.method) ? undefined : await request.text();
  const forward = (token: string | undefined) =>
    fetch(`${BACKEND_API}/${target}${request.nextUrl.search}`, {
      method: request.method,
      body,
      cache: "no-store",
      headers: { "Content-Type": "application/json", ...(token ? { Authorization: `Bearer ${token}` } : {}) },
    });

  try {
    let upstream = await forward(request.cookies.get(ACCESS_COOKIE)?.value);
    let renewed: TokenPair | null = null;
    const refresh = request.cookies.get(REFRESH_COOKIE)?.value;
    if (upstream.status === 401 && refresh) {
      const result = await fetch(`${BACKEND_API}/auth/refresh`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ refresh_token: refresh }),
        cache: "no-store",
      });
      if (result.ok) {
        renewed = (await result.json()) as TokenPair;
        upstream = await forward(renewed.access_token);
      }
    }
    const response = new NextResponse(upstream.status === 204 ? null : await upstream.text(), {
      status: upstream.status,
      headers: { "Content-Type": "application/json" },
    });
    if (renewed) setSession(response, renewed);
    if (upstream.status === 401) clearSession(response);
    return response;
  } catch {
    return NextResponse.json({ detail: "Backend unavailable" }, { status: 502 });
  }
}

export { handle as GET, handle as POST, handle as PUT, handle as PATCH, handle as DELETE };
