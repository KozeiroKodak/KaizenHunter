"""Local Git and file-integrity evidence verification (no external dependencies).

Only checks facts available in the repository. It never authenticates the
author of a report, a human approval, or the provenance of a test run.
"""
import hashlib
import json
import pathlib
import re
import subprocess

SHA256_RE = re.compile(r"^[a-f0-9]{64}$")
GIT_SHA_RE = re.compile(r"^[a-f0-9]{40,64}$")


def _git(repo, *args):
    process = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True, text=True, check=False, timeout=15,
    )
    if process.returncode:
        raise ValueError("git:" + (process.stderr.strip() or "command-failed")[:200])
    return process.stdout.strip()


def verify_local(report, repo):
    """Return failures for a JSON report bound to real Git and file hashes.

    A PASS is *local integrity only*. It does not certify CI, permission,
    approvals, tests or release authorization.
    """
    failures = []
    repo = pathlib.Path(repo).resolve()
    if not isinstance(report, dict):
        return ["report:not-object"]
    if not (repo / ".git").exists():
        # Also support git worktrees (where .git is a file).
        return ["repository:not-git"] 
    try:
        head = _git(repo, "rev-parse", "HEAD")
        branch = _git(repo, "symbolic-ref", "--quiet", "--short", "HEAD")
        if _git(repo, "status", "--porcelain", "--untracked-files=no"):
            failures.append("git:dirty-tracked-files")
    except (ValueError, OSError, subprocess.TimeoutExpired):
        return ["git:unverifiable"]
    if report.get("head_sha") != head:
        failures.append("git:head-mismatch")
    if report.get("branch") != branch:
        failures.append("git:branch-mismatch")
    base = report.get("base_sha")
    if not isinstance(base, str) or not GIT_SHA_RE.fullmatch(base):
        failures.append("git:invalid-base-sha")
    else:
        try:
            _git(repo, "cat-file", "-e", base + "^{commit}")
            _git(repo, "merge-base", "--is-ancestor", base, head)
        except (ValueError, OSError, subprocess.TimeoutExpired):
            failures.append("git:base-not-ancestor")
    evidence = report.get("evidence")
    if not isinstance(evidence, list) or not evidence:
        return sorted(set(failures + ["evidence:missing"]))
    visited = set()
    for index, item in enumerate(evidence):
        prefix = f"evidence:{index}"
        if not isinstance(item, dict):
            failures.append(prefix + ":invalid-record")
            continue
        path = item.get("path")
        digest = item.get("sha256")
        if not isinstance(path, str) or not path or pathlib.PurePosixPath(path).is_absolute() or "\\" in path:
            failures.append(prefix + ":invalid-path")
            continue
        parts = pathlib.PurePosixPath(path).parts
        if any(part in (".", "..") for part in parts) or path.startswith("/"):
            failures.append(prefix + ":path-traversal")
            continue
        if path in visited:
            failures.append(prefix + ":duplicate-path")
            continue
        visited.add(path)
        if not isinstance(digest, str) or not SHA256_RE.fullmatch(digest):
            failures.append(prefix + ":invalid-sha256")
            continue
        candidate = repo / path
        try:
            if not candidate.resolve().is_relative_to(repo) or not candidate.is_file():
                failures.append(prefix + ":missing-or-unsafe-file")
                continue
            # Evidence must be committed in HEAD (not an untracked, mutable file).
            _git(repo, "cat-file", "-e", "HEAD:" + path)
            blob = subprocess.run(
                ["git", "-C", str(repo), "show", "HEAD:" + path],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False, timeout=15,
            )
            if blob.returncode:
                raise ValueError("git:blob-unavailable")
            committed = blob.stdout
            content = candidate.read_bytes()
            if hashlib.sha256(content).hexdigest() != digest or content != committed:
                failures.append(prefix + ":hash-or-commit-mismatch")
        except (ValueError, OSError, subprocess.TimeoutExpired):
            failures.append(prefix + ":not-committed")
    return sorted(set(failures))


def main(argv=None):
    import argparse
    parser = argparse.ArgumentParser(description="Verify local Git and SHA256 evidence")
    parser.add_argument("report", type=pathlib.Path)
    parser.add_argument("--repo", type=pathlib.Path, default=pathlib.Path("."))
    args = parser.parse_args(argv)
    try:
        report = json.loads(args.report.read_text(encoding="utf-8"))
        failures = verify_local(report, args.repo)
    except (OSError, ValueError) as exc:
        print(json.dumps({"status": "BLOCK", "errors": [str(exc)]}))
        return 2
    print(json.dumps({"status": "BLOCK" if failures else "PASS", "errors": failures}))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
