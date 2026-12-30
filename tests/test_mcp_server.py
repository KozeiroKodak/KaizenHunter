import json
import pathlib
import subprocess
import sys
import unittest

from kaizen.mcp_server import PROTOCOL, handle


def req(method, params=None, id=1):
    return {"jsonrpc": "2.0", "id": id, "method": method, "params": params or {}}


class MCPTests(unittest.TestCase):
    def test_initialize_legacy(self):
        out = handle(req("initialize", {"protocolVersion": PROTOCOL}))
        self.assertEqual(out["result"]["protocolVersion"], PROTOCOL)

    def test_modern_version_fails_instead_of_lying(self):
        out = handle(req("initialize", {"protocolVersion": "2026-07-28"}))
        self.assertEqual(out["error"]["code"], -32602)

    def test_list_readonly_tools(self):
        names = {x["name"] for x in handle(req("tools/list"))["result"]["tools"]}
        self.assertEqual(names, {"kaizen_validate_report", "kaizen_check_repository"})

    def test_unknown_tool_rejected(self):
        out = handle(req("tools/call", {"name": "shell", "arguments": {"report": {}}}))
        self.assertEqual(out["error"]["code"], -32602)

    def test_missing_repo_rejected(self):
        out = handle(req("tools/call", {"name": "kaizen_check_repository", "arguments": {"report": {}}}))
        self.assertEqual(out["error"]["code"], -32602)

    def test_missing_authorization_is_block(self):
        out = handle(req("tools/call", {"name": "kaizen_validate_report", "arguments": {"report": {}}}))
        self.assertTrue(out["result"]["isError"])
        self.assertEqual(json.loads(out["result"]["content"][0]["text"])["status"], "BLOCK")

    def test_notification_has_no_response(self):
        self.assertIsNone(handle({"jsonrpc": "2.0", "method": "notifications/initialized"}))

    def test_stdio_roundtrip(self):
        payload = "\n".join(json.dumps(x) for x in [
            req("initialize", {"protocolVersion": PROTOCOL}, 1),
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            req("tools/list", id=2),
        ]) + "\n"
        proc = subprocess.run(
            [sys.executable, "-m", "kaizen.mcp_server"], input=payload,
            text=True, capture_output=True, timeout=10,
            cwd=pathlib.Path(__file__).resolve().parents[1],
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        responses = [json.loads(line) for line in proc.stdout.splitlines()]
        self.assertEqual([r["id"] for r in responses], [1, 2])


if __name__ == "__main__":
    unittest.main()
