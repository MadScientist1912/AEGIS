import { readFile } from "node:fs/promises";
import { resolve } from "node:path";
import { NextRequest } from "next/server";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

async function proxy(request: NextRequest, context: { params: Promise<{ path: string[] }> }) {
  const { path } = await context.params;
  if (path[0] !== "v1" || path.some(x => !/^[a-zA-Z0-9_-]+$/.test(x))) {
    return Response.json({ detail: "Unknown API route" }, { status: 404 });
  }
  const origin = request.headers.get("origin");
  if (!["GET", "HEAD"].includes(request.method) && !["http://127.0.0.1:3140", "http://localhost:3140"].includes(origin || "")) {
    return Response.json({ detail: "Request origin is not allowed", reason_code: "ORIGIN_FORBIDDEN" }, { status: 403 });
  }
  try {
    const token = process.env.AEGIS_OWNER_SESSION_SECRET || (await readFile(resolve(process.cwd(), "../../var/owner-token"), "utf8")).trim();
    const body = ["GET", "HEAD"].includes(request.method) ? undefined : await request.text();
    if (body && Buffer.byteLength(body) > 8_000_000) return Response.json({ detail: "Upload exceeds 8 MB" }, { status: 413 });
    const response = await fetch(`http://127.0.0.1:8765/${path.join("/")}${request.nextUrl.search}`, {
      method: request.method, body, cache: "no-store", redirect: "error", signal: AbortSignal.timeout(120_000),
      headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json",
        "Idempotency-Key": request.headers.get("Idempotency-Key") || "" },
    });
    return new Response(await response.text(), { status: response.status,
      headers: { "Content-Type": response.headers.get("Content-Type") || "application/json", "Cache-Control": "no-store" } });
  } catch {
    return Response.json({ detail: "The AEGIS API is unavailable. Start the local API on port 8765.", reason_code: "API_UNAVAILABLE" }, { status: 503 });
  }
}
export { proxy as GET, proxy as POST, proxy as PATCH, proxy as DELETE };
