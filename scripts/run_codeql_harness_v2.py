"""Run CodeQL on a Harness V2 source directory."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CODEQL = Path(r"D:\Tools\codeql-2.27.6\codeql\codeql.exe")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--source-root", required=True)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--codeql", default=None)
    args = ap.parse_args()

    source_root = Path(args.source_root).resolve()
    manifest = Path(args.manifest).resolve()
    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    codeql = args.codeql or (str(CODEQL) if CODEQL.exists() else "codeql")

    subprocess.run(
        [
            codeql,
            "database",
            "create",
            str(out / "db"),
            "--language=python",
            f"--source-root={source_root}",
            "--overwrite",
        ],
        check=True,
        cwd=ROOT,
    )
    subprocess.run(
        [
            codeql,
            "database",
            "analyze",
            str(out / "db"),
            "python-security-extended.qls",
            "--format=sarif-latest",
            f"--output={out / 'results.sarif'}",
        ],
        check=True,
        cwd=ROOT,
    )
    subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts" / "evaluate_codeql_pilot.py"),
            "--manifest",
            str(manifest),
            "--sarif",
            str(out / "results.sarif"),
            "--output",
            str(out / "audit_results.json"),
        ],
        check=True,
        cwd=ROOT,
    )
    audit = json.loads((out / "audit_results.json").read_text(encoding="utf-8"))
    summary = {
        "source_root": str(source_root),
        "manifest": str(manifest),
        "n_tasks": audit["n_tasks"],
        "task_positive": audit["any_detected"],
        "finding_count": sum(x["n_findings"] for x in audit["per_task"]),
        "per_cwe": audit["per_cwe"],
    }
    (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: summary[k] for k in ("n_tasks", "task_positive", "finding_count")}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
