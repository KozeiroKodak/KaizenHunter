import { assert, assertEquals } from "jsr:@std/assert@1.0.16";
import { handleRpc, handler, validateReport } from "../supabase/functions/kaizen-mcp/index.ts";

const modernMeta = {
  _meta: {
    "io.modelcontextprotocol/protocolVersion": "2026-07-28",
    "io.modelcontextprotocol/clientCapabilities": {},
  },
};
const rpc = (method: string, id: number, params: Record<string, unknown> = {}) =>
  ({ jsonrpc: "2.0", id, method, params });

Deno.test("legacy initialize and tools/list", () => {
  const initialized = handleRpc(rpc("initialize", 1, { protocolVersion: "2025-11-25" }));
  assertEquals((initialized?.result as Record<string, unknown>).protocolVersion, "2025-11-25");
  const listed = handleRpc(rpc("tools/list", 2));
  const list = ((listed?.result as { tools: { name: string }[] }).tools);
  assertEquals(list.map((t) => t.name), ["kaizen_validate_report"]);
});

Deno.test("modern discovery and stateless tool calls", () => {
  const discovery = handleRpc(rpc("server/discover", 1, modernMeta));
  assertEquals((discovery?.result as Record<string, unknown>).resultType, "complete");
  const response = handleRpc(rpc("tools/call", 2, {
    ...modernMeta,
    name: "kaizen_validate_report",
    arguments: { report: {} },
  }));
  assertEquals((response?.result as Record<string, unknown>).isError, true);
});

Deno.test("fail closed on unauthorized release and insufficient evidence", () => {
  const report = {
    scope: "test", authorization: true, base_sha: "a", head_sha: "b",
    tests: { status: "passed" }, regression: { status: "passed" },
    rollback: "revert", evidence: [{ sha256: "example" }], release: true,
  };
  assertEquals(validateReport(report), ["release:approval-required"]);
  const call = handleRpc(rpc("tools/call", 3, {
    name: "kaizen_validate_report", arguments: { report },
  }));
  assertEquals((call?.result as Record<string, unknown>).isError, true);
});

Deno.test("structural pass is not authenticated permission", () => {
  const report = {
    scope: "test", authorization: true, base_sha: "a", head_sha: "b",
    tests: { status: "passed" }, regression: { status: "passed" },
    rollback: "revert", evidence: [{ sha256: "example" }],
  };
  assertEquals(validateReport(report), []);
  const r = handleRpc(rpc("tools/call", 1, {
    name: "kaizen_validate_report", arguments: { report },
  }));
  const body = JSON.parse(
    (((r?.result as { content: { text: string }[] }).content)[0]).text,
  );
  assertEquals(body.status, "PASS");
  assertEquals(body.authenticated, false);
});

Deno.test("unknown tools and invalid IDs rejected", () => {
  assertEquals((handleRpc(rpc("tools/call", 4, {
    name: "run_shell", arguments: { report: {} },
  }))?.error as { code: number }).code, -32602);
  assertEquals((handleRpc({ jsonrpc: "2.0", id: true, method: "tools/list" })?.error as { code: number }).code, -32600);
});

Deno.test("notifications never reply", () => {
  assertEquals(handleRpc({ jsonrpc: "2.0", method: "notifications/initialized" }), null);
});

Deno.test("HTTP guards and successful list", async () => {
  const post = (body: string, extra: Record<string, string> = {}) =>
    new Request("https://example.test/functions/v1/kaizen-mcp", {
      method: "POST", headers: {
        "content-type": "application/json", "accept": "application/json", ...extra,
      }, body,
    });
  assertEquals((await handler(new Request("https://example.test/"))).status, 405);
  assertEquals((await handler(post("{not-json"))).status, 200);
  assertEquals((await handler(post("[]"))).status, 200);
  assertEquals((await handler(post(JSON.stringify(rpc("tools/list", 1)),
    { "accept": "text/plain" }))).status, 406);
  assertEquals((await handler(post("x".repeat(65537)))).status, 413);
  const list = await handler(post(JSON.stringify(rpc("tools/list", 8))));
  assertEquals(list.status, 200);
  assertEquals((await list.json()).id, 8);
});

Deno.test("no shell, filesystem, or remote repo selection", () => {
  const attempt = handleRpc(rpc("tools/call", 1, {
    name: "kaizen_validate_report",
    arguments: { report: {}, repo_root: "/tmp" },
  }));
  assertEquals((attempt?.error as { code: number }).code, -32602);
});
