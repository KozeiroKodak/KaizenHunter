"""Fail-closed aggregate check: declarative policy AND local Git integrity.

This module deliberately does not authenticate approvals, test runs or CI.
"""
import argparse
import json
import pathlib

from kaizen.cli import validate
from kaizen.evidence import verify_local


def check(report, repo):
    """Return independently scoped findings from both checks."""
    return sorted(set("policy:" + x for x in validate(report)) |
                  set("integrity:" + x for x in verify_local(report, repo)))


def main(argv=None):
    parser = argparse.ArgumentParser(description="Kaizen combined policy + integrity gate")
    parser.add_argument("report", type=pathlib.Path)
    parser.add_argument("--repo", type=pathlib.Path, default=pathlib.Path("."))
    args = parser.parse_args(argv)
    try:
        document = json.loads(args.report.read_text(encoding="utf-8"))
        if not isinstance(document, dict):
            raise ValueError("report must be an object")
        failures = check(document, args.repo)
    except (OSError, ValueError) as exc:
        print(json.dumps({"status": "BLOCK", "errors": [str(exc)]}))
        return 2
    print(json.dumps({"status": "BLOCK" if failures else "PASS", "errors": failures}))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
