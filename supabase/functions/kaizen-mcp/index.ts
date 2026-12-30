/**
 * MCP-HTTP-01: public, stateless, read-only HTTP adapter.
 * No filesystem, secrets, database, shell, or privileged GitHub access.
 * IMPORTANT: PASS is a declaration-only check, NOT proof of CI/approval.
 * A dedicated isolated Edge Functions project is needed to deploy this.
 */

const LEGACY = "2025-11-25";
const MODERN = "2026-07-28";
const SERVER = { name: "kaizenhunter", version: "0.3.0-experimental" };
const MAX_BODY_BYTES = 64 * 1024;
const REQUIRED = [
  "scope", "authorization", "base_sha", "head_sha",
  "tests", "regression", "rollback", "evidence",
];

const tools = [{
  name: "kaizen_validate_report",
  description: "Read-only structural governance report check. PASS does NOT authenticate evidence, approvals, CI, or grant permission to release.",
  annotations: { readOnlyHint: true, destructiveHint: false, openWorldHint: false, idempotentHint: true },
  inputSchema: {
    type: "object", additionalProperties: false,
    properties: { report: { type: "object" } }, required: ["report"],
  },
}];

type Json = null | boolean | number | string | Json[] | { [key: string]: Json };
type Payload = { jsonrpc?: unknown; id?: unknown; method?: unknown; params?: unknown };

function missing(value: unknown): boolean {
  return value === undefined || value === null || value === "" ||
    (Array.isArray(value) && value.length === 0) ||
    (typeof value === "object" && !Array.isArray(value) &&
      value !== null && Object.keys(value).length === 0);
}

/** Port of kaizen/cli.py validate(report), behavior intentionally limited to declarations. */
export function validateReport(report: Record<string, unknown>): string[] {
  const errors: string[] = [];
  for (const key of REQUIRED) {
    if (missing(report[key])) errors.push(`missing:${key}`);
  }
  if (report.authorization !== true) errors.push("authorization:not-approved");
  for (const key of ["tests", "regression"]) {
    const value = report[key];
    if (value === null || typeof value !== "object" || Array.isArray(value) ||
        !["passed", "not_applicable"].includes((value as Record<string, unknown>).status as string)) {
      errors.push(`${key}:not-passed`);
    } else if ((value as Record<string, unknown>).status === "not_applicable" &&
               !(value as Record<string, unknown>).reason) {
      errors.push(`${key}:missing-na-reason`);
    }
  }
  if (!Array.isArray(report.evidence) || report.evidence.length === 0) errors.push("evidence:empty");
  if (report.risk === "critical" && report.independent_review !== true)
    errors.push("critical:independent-review-required");
  if (report.release === true && report.release_approval !== true)
    errors.push("release:approval-required");
  return [...new Set(errors)].sort();
}

function error(id: unknown, code: number, message: string) {
  return { jsonrpc: "2.0", id: id ?? null, error: { code, message } };
}
function result(id: unknown, data: Record<string, unknown>) {
  return { jsonrpc: "2.0", id, result: data };
}
function isRecord(v: unknown): v is Record<string, unknown> {
  return !!v && typeof v === "object" && !Array.isArray(v);
}

export function handleRpc(request: unknown): Record<string, unknown> | null {
  if (!isRecord(request) || request.jsonrpc !== "2.0" ||
      typeof request.method !== "string")
    return error(null, -32600, "Invalid Request");

  const rpc = request as Payload;
  if (!Object.hasOwn(request, "id")) return null; // notification
  const id = rpc.id;
  if (!(typeof id === "string" || (typeof id === "number" && Number.isSafeInteger(id))))
    return error(null, -32600, "Invalid Request ID");

  const params = rpc.params ?? {};
  if (!isRecord(params)) return error(id, -32602, "Invalid params");

  if (rpc.method === "initialize") {
    if (params.protocolVersion !== LEGACY) return error(id, -32602, "Unsupported legacy protocol version");
    return result(id, { protocolVersion: LEGACY, capabilities: { tools: {} }, serverInfo: SERVER });
  }
  const meta = params._meta;
  const modern = rpc.method === "server/discover" || meta !== undefined;
  if (modern) {
    if (!isRecord(meta) || meta["io.modelcontextprotocol/protocolVersion"] !== MODERN)
      return error(id, -32022, "Unsupported protocol version");
    if (!isRecord(meta["io.modelcontextprotocol/clientCapabilities"]))
      return error(id, -32602, "Missing client capabilities");
  }
  const wrap = (data: Record<string, unknown>): Record<string, unknown> =>
    modern ? { ...data, resultType: "complete",
               _meta: { "io.modelcontextprotocol/serverInfo": SERVER } } : data;

  if (rpc.method === "server/discover") {
    return result(id, wrap({
      supportedVersions: [MODERN, LEGACY], capabilities: { tools: { listChanged: false } },
      ttlMs: 300000, cacheScope: "public",
    }));
  }
  if (rpc.method === "ping" && !modern) return result(id, {});
  if (rpc.method === "tools/list") {
    if (modern && params.cursor !== undefined) return error(id, -32602, "Unknown cursor");
    return result(id, wrap({ tools, ...(modern ? { ttlMs: 300000, cacheScope: "public" } : {}) }));
  }
  if (rpc.method === "tools/call") {
    if (params.name !== "kaizen_validate_report") return error(id, -32602, "Unknown tool");
    const args = params.arguments;
    if (!isRecord(args) || Object.keys(args).length !== 1 || !isRecord(args.report))
      return error(id, -32602, "Expected an object-valued report");
    const failures = validateReport(args.report);
    return result(id, wrap({
      content: [{ type: "text", text: JSON.stringify({
        status: failures.length ? "BLOCK" : "PASS", errors: failures,
        authenticated: false,
        limitation: "Structural validation only. Does not authenticate evidence, CI, reviews or approvals.",
      }) }],
      isError: failures.length > 0,
    }));
  }
  return error(id, -32601, "Method not found");
}

const RESPONSE_HEADERS = {
  "content-type": "application/json; charset=utf-8",
  "cache-control": "no-store",
  "x-content-type-options": "nosniff",
  "access-control-allow-origin": "*",
  "access-control-allow-methods": "POST, OPTIONS",
  "access-control-allow-headers": "content-type, accept, mcp-protocol-version, mcp-session-id",
};

export async function handler(request: Request): Promise<Response> {
  if (request.method === "OPTIONS") return new Response(null, { status: 204, headers: RESPONSE_HEADERS });
  if (request.method !== "POST") return Response.json(
    { error: "Method not allowed" }, { status: 405, headers: RESPONSE_HEADERS });

  const type = request.headers.get("content-type") ?? "";
  const accept = request.headers.get("accept") ?? "";
  if (!type.toLowerCase().includes("application/json"))
    return Response.json({ error: "Expected application/json" },
      { status: 415, headers: RESPONSE_HEADERS });
  if (!accept.includes("application/json") && !accept.includes("text/event-stream"))
    return Response.json({ error: "MCP requires application/json or text/event-stream accept" },
      { status: 406, headers: RESPONSE_HEADERS });

  const raw = await request.text();
  if (new TextEncoder().encode(raw).byteLength > MAX_BODY_BYTES)
    return Response.json({ error: "Request too large" }, { status: 413, headers: RESPONSE_HEADERS });

  let input: unknown;
  try {
    input = JSON.parse(raw) as Json;
  } catch {
    return Response.json(error(null, -32700, "Parse error"), { headers: RESPONSE_HEADERS });
  }
  if (Array.isArray(input)) return Response.json(error(null, -32600, "Batch not supported"),
    { headers: RESPONSE_HEADERS });
  const output = handleRpc(input);
  return output === null
    ? new Response(null, { status: 202, headers: RESPONSE_HEADERS })
    : Response.json(output, { headers: RESPONSE_HEADERS });
}

if (import.meta.main) Deno.serve(handler);
