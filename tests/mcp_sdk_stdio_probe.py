"""Actual stdio compatibility test against the official MCP Python SDK v2.

Run only in CI's isolated Python 3.11 job with mcp==2.4.1 installed.
No credentials, production deployment or repository mutation.
"""
import asyncio
import json
import pathlib
import sys

from mcp import Client, StdioServerParameters

ROOT = pathlib.Path(__file__).resolve().parents[1]
TOOLS = {"kaizen_validate_report", "kaizen_check_repository"}


async def probe(mode, expected):
    target = StdioServerParameters(
        command=sys.executable,
        args=["-m", "kaizen.mcp_server"],
        env={"PYTHONPATH": str(ROOT)},
    )
    async with Client(target, mode=mode, read_timeout_seconds=10) as client:
        assert client.protocol_version == expected, (
            mode, client.protocol_version, expected
        )
        listed = await client.list_tools()
        assert {t.name for t in listed.tools} == TOOLS
        for tool in listed.tools:
            assert tool.annotations is not None
            assert tool.annotations.read_only_hint is True
        result = await client.call_tool(
            "kaizen_validate_report", {"report": {}}
        )
        assert result.is_error is True
        message = json.loads(result.content[0].text)
        assert message["status"] == "BLOCK"
        print("SDK_STDIO_PASS", mode, client.protocol_version, len(listed.tools))


async def main():
    await probe("legacy", "2025-11-25")
    await probe("auto", "2026-07-28")


if __name__ == "__main__":
    asyncio.run(main())
