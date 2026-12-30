"""MCP-01: boundary/regression tests for the real stdio process.

These are stdlib-only protocol probes, not certification of official SDK/client
interoperability. All inputs are controlled, and no credentials are needed.
"""
import json
import pathlib
import subprocess
import sys
import unittest

from kaizen.mcp_server import META_CAPABILITIES, META_VERSION, MODERN_PROTOCOL

ROOT = pathlib.Path(__file__).resolve().parents[1]


def message(method, request_id, params=None):
    return {"jsonrpc": "2.0", "id": request_id, "method": method,
            "params": params if params is not None else {}}


def modern(params=None):
    return {"_meta": {META_VERSION: MODERN_PROTOCOL, META_CAPABILITIES: {}},
            **(params or {})}


def run_stdio(messages):
    data = "\n".join(json.dumps(m) if not isinstance(m, str) else m
                     for m in messages) + "\n"
    return subprocess.run(
        [sys.executable, "-m", "kaizen.mcp_server"],
        input=data, text=True, capture_output=True, timeout=10, cwd=ROOT,
    )


class MCPBoundaryTests(unittest.TestCase):
    def test_malformed_input_does_not_kill_process_or_echo_input(self):
        marker = "MCP01_PRIVATE_MARKER_DO_NOT_ECHO"
        proc = run_stdio([
            '{"jsonrpc": "2.0", "id": 1, "method": "tools/list", "x": "' + marker,
            message("tools/list", 2),
        ])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertNotIn(marker, proc.stdout + proc.stderr)
        replies = [json.loads(line) for line in proc.stdout.splitlines()]
        self.assertEqual(len(replies), 2)
        self.assertEqual(replies[0]["error"]["code"], -32700)
        self.assertEqual(replies[1]["id"], 2)
        self.assertEqual(len(replies[1]["result"]["tools"]), 2)

    def test_notifications_never_generate_stdout(self):
        proc = run_stdio([
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            message("ping", 7),
            {"jsonrpc": "2.0", "method": "notifications/cancelled",
             "params": {"requestId": 7}},
        ])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        replies = [json.loads(line) for line in proc.stdout.splitlines()]
        self.assertEqual(len(replies), 1)
        self.assertEqual(replies[0]["id"], 7)
        self.assertEqual(replies[0]["result"], {})

    def test_modern_tools_list_and_call_mixed_with_legacy(self):
        proc = run_stdio([
            message("server/discover", 1, modern()),
            message("tools/list", 2, modern()),
            message("tools/call", 3, modern({
                "name": "kaizen_validate_report", "arguments": {"report": {}}})),
            message("tools/list", 4),
        ])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        replies = [json.loads(line) for line in proc.stdout.splitlines()]
        self.assertEqual([r["id"] for r in replies], [1, 2, 3, 4])
        for r in replies[:3]:
            self.assertEqual(r["result"]["resultType"], "complete")
        self.assertEqual(replies[2]["result"]["isError"], True)
        self.assertEqual(json.loads(
            replies[2]["result"]["content"][0]["text"])["status"], "BLOCK")
        self.assertNotIn("resultType", replies[3]["result"])

    def test_no_repository_override_and_unknown_tool_rejected(self):
        proc = run_stdio([
            message("tools/call", 1, {
                "name": "kaizen_check_repository",
                "arguments": {"report": {}, "repo_root": "/tmp"}}),
            message("tools/call", 2, {
                "name": "execute_shell", "arguments": {"report": {}}}),
            message("tools/call", 3, {
                "name": "kaizen_check_repository", "arguments": {"report": {}}}),
        ])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        replies = [json.loads(line) for line in proc.stdout.splitlines()]
        self.assertEqual([r["error"]["code"] for r in replies],
                         [-32602, -32602, -32602])
        self.assertEqual(proc.stderr, "")


if __name__ == "__main__":
    unittest.main()
