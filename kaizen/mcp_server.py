"""Small read-only MCP stdio adapter for legacy protocol 2025-11-25.

Never changes files or executes agent-supplied commands. The scope is
deliberately narrow: validate a JSON report and verify against a fixed repo.
This is not a full MCP implementation or a 2026-07-28 server.
"""
import json
import os
import pathlib
import sys

from kaizen.check import check
from kaizen.cli import validate

PROTOCOL = "2025-11-25"
SERVER = {"name": "kaizenhunter", "version": "0.2.0"}

TOOLS = [
    {
        "name": "kaizen_validate_report",
        "description": "Read-only declaration check. A PASS does not authenticate approvals or tests.",
        "inputSchema": {
            "type": "object", "additionalProperties": False,
            "properties": {"report": {"type": "object"}},
            "required": ["report"],
        },
    },
    {
        "name": "kaizen_check_repository",
        "description": "Read-only combined report and local Git evidence check against server-configured repository. No release authorization.",
        "inputSchema": {
            "type": "object", "additionalProperties": False,
            "properties": {"report": {"type": "object"}},
            "required": ["report"],
        },
    },
]


def _error(request_id, code, message):
    return {"jsonrpc": "2.0", "id": request_id, "error": {"code": code, "message": message}}


def handle(request, repo_root=None):
    """Return a JSON-RPC response or None for a notification."""
    if not isinstance(request, dict) or request.get("jsonrpc") != "2.0":
        return _error(None, -32600, "Invalid Request")
    method = request.get("method")
    if not isinstance(method, str):
        return _error(request.get("id"), -32600, "Invalid Request")
    if "id" not in request:
        return None
    rid = request["id"]
    params = request.get("params", {})
    if not isinstance(params, dict):
        return _error(rid, -32602, "Invalid params")
    if method == "initialize":
        requested = params.get("protocolVersion")
        if requested != PROTOCOL:
            return _error(rid, -32602, "Unsupported protocol version")
        result = {"protocolVersion": PROTOCOL, "capabilities": {"tools": {}}, "serverInfo": SERVER}
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": TOOLS}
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
            # Never leak repository contents or traceback through MCP.
            response = _error(None, -32603, "Internal error")
        if response is not None:
            sys.stdout.write(json.dumps(response, separators=(",", ":")) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
