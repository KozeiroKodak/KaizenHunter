"""Conservative Kaizen bootstrap for an existing Git project.

Dry-run by default. Never overwrites files, follows target symlinks, or
modifies repositories outside the explicitly selected root.
"""
import argparse
import hashlib
import json
import pathlib
import subprocess

POLICIES = ("KAIZEN.md", "PIM.md", "MTP.md", "QUALITY_GATE.md", "SECURITY.md", "PRIVACY.md")
AGENT_TEXT = """# Kaizen Universal — regras locais
Antes de modificar este projeto, leia todos os arquivos em `.kaizen/`.
Regras mais restritivas existentes continuam válidas.
Confirme repositório, branch, SHA, escopo, autorização, testes e rollback.
Bloqueie conflito entre agentes; não faça force push, bypass nem autoaprovação.
Use OTA oficial quando disponível e aplicável. Não declare release sem evidência.
"""


def _root(root):
    result = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "--show-toplevel"],
        text=True, capture_output=True, timeout=10, check=False,
    )
    if result.returncode or pathlib.Path(result.stdout.strip()).resolve() != root:
        raise ValueError("target must be the root of an existing Git working tree")


def prepare(target, source=None):
    """Return (files, problems) without writing anything."""
    input_target = pathlib.Path(target)
    if input_target.is_symlink():
        return {}, ["target:symlink-not-allowed"]
    target = input_target.resolve()
    source = pathlib.Path(source or pathlib.Path(__file__).resolve().parents[1]).resolve()
    if not target.is_dir() or target.is_symlink():
        return {}, ["target:not-directory"]
    try:
        _root(target)
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return {}, ["target:not-git-root"]
    if source == target:
        return {}, ["target:source-repository"]
    policy_dir = target / ".kaizen"
    if policy_dir.is_symlink() or (policy_dir.exists() and not policy_dir.is_dir()):
        return {}, ["target:unsafe-policy-directory"]
    files = {target / "AGENTS.md": AGENT_TEXT.encode("utf-8")}
    for name in POLICIES:
        src = source / name
        if not src.is_file() or src.is_symlink():
            return {}, ["source:missing-" + name]
        files[policy_dir / name] = src.read_bytes()
    errors = ["exists:" + str(p.relative_to(target)) for p in files if p.exists() or p.is_symlink()]
    return files, errors


def bootstrap(target, apply=False, source=None):
    files, errors = prepare(target, source)
    if errors:
        return {"status": "BLOCK", "errors": errors, "created": []}
    target = pathlib.Path(target).resolve()
    summary = [{"path": str(path.relative_to(target)), "sha256": hashlib.sha256(content).hexdigest()}
               for path, content in files.items()]
    if not apply:
        return {"status": "DRY_RUN", "errors": [], "files": summary, "created": []}
    created = []
    policy_dir = target / ".kaizen"
    created_dir = not policy_dir.exists()
    try:
        policy_dir.mkdir(exist_ok=True)
        if policy_dir.is_symlink() or not policy_dir.is_dir():
            raise OSError("unsafe-policy-directory")
        for dest, data in files.items():
            # Exclusive creation defends against races and existing files.
            with dest.open("xb") as handle:
                handle.write(data)
            created.append(dest)
    except OSError:
        for dest in reversed(created):
            dest.unlink(missing_ok=True)
        if created_dir:
            try:
                policy_dir.rmdir()
            except OSError:
                pass
        return {"status": "BLOCK", "errors": ["install:write-failed"], "created": []}
    return {"status": "INSTALLED", "errors": [], "files": summary,
            "created": [str(p.relative_to(target)) for p in created]}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Install Kaizen policy without replacing project files")
    parser.add_argument("target", type=pathlib.Path, help="root of an existing Git repository")
    parser.add_argument("--apply", action="store_true", help="write only after conflict-free preflight")
    args = parser.parse_args(argv)
    result = bootstrap(args.target, apply=args.apply)
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result["status"] in ("DRY_RUN", "INSTALLED") else 1


if __name__ == "__main__":
    raise SystemExit(main())
