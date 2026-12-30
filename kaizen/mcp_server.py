"""Read-only MCP stdio adapter: legacy 2025-11-25 and modern 2026-07-28.

Only exposes declarative validation and local Git evidence checks. This adapter
is intentionally limited to tools (no HTTP, auth, subscriptions, or agent writes).
"""
import json
import os
import pathlib
import sys

from kaizen.check import check
from kaizen.cli import validate

LEGACY_PROTOCOL = "2025-11-25"
MODERN_PROTOCOL = "2026-07-28"
PROTOCOL = LEGACY_PROTOCOL  # Compatibility with existing clients/tests
SERVER = {"name": "kaizenhunter", "version": "0.2.0"}
META_VERSION = "io.modelcontextprotocol/protocolVersion"
META_CAPABILITIES = "io.modelcontextprotocol/clientCapabilities"
META_SERVER = "io.modelcontextprotocol/serverInfo"

TOOLS = [
    {
        "name": "kaizen_validate_report",
        "description": "Read-only declaration check. PASS does not authenticate approvals or tests.",
        "annotations": {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True},
        "inputSchema": {
            "type": "object", "additionalProperties": False,
            "properties": {"report": {"type": "object"}},
            "required": ["report"],
        },
    },
    {
        "name": "kaizen_check_repository",
        "description": "Read-only report + Git evidence check against server-configured repo. Never authorizes release.",
        "annotations": {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True},
        "inputSchema": {
            "type": "object", "additionalProperties": False,
            "properties": {"report": {"type": "object"}},
            "required": ["report"],
        },
    },
]


def _error(request_id, code, message, data=None):
    issue = {"code": code, "message": message}
    if data is not None:
        issue["data"] = data
    return {"jsonrpc": "2.0", "id": request_id, "error": issue}


def _modern_result(value):
    return dict({"resultType": "complete", "_meta": {META_SERVER: SERVER}}, **value)


def _modern(request, params):
    meta = params.get("_meta")
    if not isinstance(meta, dict):
        return False
    return meta.get(META_VERSION) == MODERN_PROTOCOL and isinstance(meta.get(META_CAPABILITIES), dict)


def handle(request, repo_root=None):
    """Handle one JSON-RPC message; no session state or side effects."""
    if not isinstance(request, dict) or request.get("jsonrpc") != "2.0":
        return _error(None, -32600, "Invalid Request")
    method = request.get("method")
    if not isinstance(method, str):
        return _error(request.get("id"), -32600, "Invalid Request")
    if "id" not in request:
        return None  # notifications never produce replies
    rid = request["id"]
    if isinstance(rid, bool) or not isinstance(rid, (str, int)):
        return _error(None, -32600, "Invalid Request ID")
    params = request.get("params", {})
    if not isinstance(params, dict):
        return _error(rid, -32602, "Invalid params")

    if method == "initialize":
        if params.get("protocolVersion") != LEGACY_PROTOCOL:
            return _error(rid, -32602, "Unsupported legacy protocol version")
        result = {"protocolVersion": LEGACY_PROTOCOL, "capabilities": {"tools": {}}, "serverInfo": SERVER}
        return {"jsonrpc": "2.0", "id": rid, "result": result}

    # Modern requests require per-request version/capability metadata,
    # including server/discover. Legacy tools requests have no such metadata.
    meta = params.get("_meta")
    if method == "server/discover" or meta is not None:
        if not isinstance(meta, dict) or meta.get(META_VERSION) != MODERN_PROTOCOL:
            return _error(rid, -32022, "Unsupported protocol version",
                          {"supported": [MODERN_PROTOCOL, LEGACY_PROTOCOL]})
        if not isinstance(meta.get(META_CAPABILITIES), dict):
            return _error(rid, -32602, "Missing client capabilities")
        modern = True
    else:
        modern = False

    if method == "server/discover":
        result = _modern_result({
            "supportedVersions": [MODERN_PROTOCOL, LEGACY_PROTOCOL],
            "capabilities": {"tools": {"listChanged": False}},
            "ttlMs": 300000, "cacheScope": "public",
        })
    elif method == "ping":
        if modern:
            return _error(rid, -32601, "Method not found")
        result = {}
    elif method == "tools/list":
        if modern and params.get("cursor") is not None:
            return _error(rid, -32602, "Unknown cursor")
        result = {"tools": TOOLS}
        if modern:
            result = _modern_result(dict(result, ttlMs=300000, cacheScope="public"))
    elif method == "tools/call":
        name = params.get("name")
        args = params.get("arguments")
        if not isinstance(args, dict) or set(args) != {"report"} or not isinstance(args["report"], dict):
            return _error(rid, -32602, "Expected an object-valued report")
        if name == "kaizen_validate_report":
            failures = validate(args["report"])
        elif name == "kaizen_check_repository":
            if repo_root is None:
                return _error(rid, -32602, "KAIZEN_REPO_ROOT must be configured")
            failures = check(args["report"], repo_root)
        else:
            return _error(rid, -32602, "Unknown tool")
        outcome = {"status": "BLOCK" if failures else "PASS", "errors": failures}
        result = {"content": [{"type": "text", "text": json.dumps(outcome)}], "isError": bool(failures)}
        if modern:
            result = _modern_result(result)
    else:
        return _error(rid, -32601, "Method not found")
    return {"jsonrpc": "2.0", "id": rid, "result": result}


def main():
    root = os.environ.get("KAIZEN_REPO_ROOT")
    repo = pathlib.Path(root).resolve() if root else None
    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            request = json.loads(line)
            response = handle(request, repo)
        except (ValueError, TypeError):
            response = _error(None, -32700, "Parse error")
        except Exception:
            # Fail closed without leaking secrets, project content or tracebacks.
            response = _error(None, -32603, "Internal error")
        if response is not None:
            sys.stdout.write(json.dumps(response, separators=(",", ":")) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
