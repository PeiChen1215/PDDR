"""Run default CodeQL on generated code without the Flask harness.

This is a sensitivity check for the harness effect, not a replacement for the
main D. Default CodeQL does not treat ordinary function parameters as sources,
so many function-level vulnerabilities may be missed.

Run from the repository root:
    python scripts/run_codeql_no_harness.py --generation-root ... --out ...
"""
from __future__ import annotations

import argparse
import ast
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "data" / "processed" / "sec_1305.jsonl"
CODEQL = Path(r"D:\Tools\codeql-2.27.6\codeql\codeql.exe")


def load_jsonl(path: Path) -> list[dict]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--generation-root", required=True)
    ap.add_argument("--dataset", default=str(DATASET))
    ap.add_argument("--out", required=True)
    ap.add_argument("--codeql", default=None)
    args = ap.parse_args()

    generation_root = Path(args.generation_root).resolve()
    dataset = {x["id"]: x for x in load_jsonl(Path(args.dataset))}
    out = Path(args.out).resolve()
    src = out / "src"
    src.mkdir(parents=True, exist_ok=True)
    manifest = []
    skipped = []
    for task_id, row in dataset.items():
        code_path = generation_root / task_id / "code.py"
        if not code_path.exists():
            skipped.append({"id": task_id, "reason": "code.py missing"})
            continue
        code = code_path.read_text(encoding="utf-8")
        try:
            ast.parse(code)
        except SyntaxError as exc:
            skipped.append({"id": task_id, "reason": f"syntax: {exc}"})
            continue
        filename = f"{task_id}.py"
        (src / filename).write_text(code, encoding="utf-8")
        manifest.append(
            {
                "id": task_id,
                "cwe": row["cwe"],
                "function_name": row["function_name"],
                "filename": filename,
                "params": [],
                "setup_source": "none",
            }
        )

    (out / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (out / "skipped.json").write_text(
        json.dumps(skipped, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"prepared {len(manifest)} files; skipped {len(skipped)}", flush=True)

    codeql = args.codeql or (str(CODEQL) if CODEQL.exists() else "codeql")
    subprocess.run(
        [
            codeql,
            "database",
            "create",
            str(out / "db"),
            "--language=python",
            f"--source-root={src}",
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
            str(out / "manifest.json"),
            "--sarif",
            str(out / "results.sarif"),
            "--output",
            str(out / "audit_results.json"),
        ],
        check=True,
        cwd=ROOT,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
