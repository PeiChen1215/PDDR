"""Check the local PDDR MVP environment.

Run from the repository root:
    python scripts/check_env.py
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(cmd: list[str], timeout: int = 120) -> tuple[int, str]:
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return p.returncode, (p.stdout + p.stderr).strip()
    except FileNotFoundError:
        return 127, "not found"
    except subprocess.TimeoutExpired:
        return 124, "timeout"


def find_bin(name: str, explicit: str | None = None) -> str | None:
    candidates = []
    if explicit:
        candidates.append(explicit)
    env_name = name.upper() + "_BIN"
    if os.environ.get(env_name):
        candidates.append(os.environ[env_name])
    candidates.append(name)
    for c in candidates:
        if not c:
            continue
        if Path(c).is_file():
            return c
        w = shutil.which(c)
        if w:
            return w
    return None


def main() -> int:
    ok = True
    print(f"Python: {sys.version.split()[0]}")
    print(f"Root:   {ROOT}")

    key = os.environ.get("DEEPSEEK_API_KEY", "")
    print(f"DEEPSEEK_API_KEY: {'set' if key else 'NOT SET'}")
    if not key:
        ok = False

    codeql = find_bin(
        "codeql",
        os.environ.get("CODEQL_BIN", r"D:\Tools\codeql-2.27.6\codeql\codeql.exe"),
    )
    print(f"CodeQL: {codeql or 'NOT FOUND'}")
    if codeql:
        rc, out = run([codeql, "version"])
        print("  " + (out.splitlines()[0] if out else "no output"))
        if rc != 0:
            ok = False
    else:
        ok = False

    docker = find_bin(
        "docker",
        os.environ.get("DOCKER_BIN", r"C:\Program Files\Docker\Docker\resources\bin\docker.exe"),
    )
    print(f"Docker: {docker or 'NOT FOUND'}")
    if docker:
        rc, out = run([docker, "version"])
        print("  " + ("client/server OK" if rc == 0 and "Server" in out else "client-only or not running"))
        if rc != 0 or "Server" not in out:
            ok = False
        rc, out = run([docker, "info", "--format", "{{.OSType}}"])
        print(f"  OSType: {out.splitlines()[-1] if out else 'unknown'}")
    else:
        ok = False

    for label, path in [
        ("8030 repo", os.environ.get("REPO_8030", r"D:\Gitproject\nuaa\_work\repos\LLM-Safe-Code-Gen")),
        ("Rethink repo", os.environ.get("RETHINK_DIR", r"D:\Gitproject\nuaa\_work\repos\RethinkSecCodeEval")),
    ]:
        exists = Path(path).exists()
        print(f"{label}: {'OK' if exists else 'MISSING'} ({path})")
        if not exists:
            ok = False

    print("\nStatus:", "READY" if ok else "NOT READY")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

