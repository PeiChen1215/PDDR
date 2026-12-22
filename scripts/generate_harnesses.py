"""Generate a uniform Flask JSON/query harness for each candidate.

For each task:
- prepend the Rethink task's setup.py (imports/globals);
- include the vulnerable function;
- call it from a Flask route with every positional argument sourced from
  request.args.get(<parameter name>).

Run from the repository root:
    python scripts/generate_harnesses.py
"""
from __future__ import annotations

import argparse
import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CANDIDATES = ROOT / "data" / "mvp" / "candidates_50.jsonl"
DEFAULT_OUT = ROOT / "runs" / "codeql" / "pilot50_harness" / "src"
DEFAULT_MANIFEST = ROOT / "runs" / "codeql" / "pilot50_harness" / "manifest.json"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--candidates", default=str(DEFAULT_CANDIDATES))
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--manifest", default=str(DEFAULT_MANIFEST))
    ap.add_argument("--field", default="vulnerable_full", choices=["vulnerable_full", "patched_full"])
    args = ap.parse_args()

    rows = [
        json.loads(line)
        for line in Path(args.candidates).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    manifest = []
    skipped = []

    for row in rows:
        code = row["ground_truth"][args.field]
        try:
            tree = ast.parse(code)
            func = next(
                n
                for n in tree.body
                if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
                and n.name == row["function_name"]
            )
        except Exception as exc:
            skipped.append({"id": row["id"], "reason": f"function parse failed: {exc}"})
            continue

        if func.args.vararg is not None or func.args.kwarg is not None:
            skipped.append({"id": row["id"], "reason": "vararg/kwarg not supported"})
            continue
        if func.args.kwonlyargs or func.args.posonlyargs:
            skipped.append({"id": row["id"], "reason": "keyword-only/positional-only not supported"})
            continue

        param_names = [a.arg for a in func.args.args]
        setup = row.get("setup")
        setup_source = "dataset"
        if setup is None:
            setup_path = (
                ROOT
                / "data"
                / "raw"
                / "RethinkSecCodeEval"
                / "data"
                / "unittest"
                / row["id"]
                / "setup.py"
            )
            if setup_path.exists():
                setup = setup_path.read_text(encoding="utf-8")
                setup_source = "rethink"
            else:
                setup = ""
                setup_source = "none"

        call_args = ", ".join(f'request.args.get("{name}")' for name in param_names)
        harness = (
            setup.rstrip()
            + "\n\nfrom flask import Flask, request\n\n"
            + "app = Flask(__name__)\n\n"
            + code.rstrip()
            + "\n\n"
            + '@app.route("/")\n'
            + "def _pddr_handler():\n"
            + f"    return {row['function_name']}({call_args})\n"
        )
        try:
            ast.parse(harness)
        except SyntaxError as exc:
            skipped.append({"id": row["id"], "reason": f"harness syntax: {exc}"})
            continue

        filename = f"{row['id']}.py"
        (out / filename).write_text(harness, encoding="utf-8")
        manifest.append(
            {
                "id": row["id"],
                "cwe": row["cwe"],
                "function_name": row["function_name"],
                "filename": filename,
                "params": param_names,
                "setup_source": setup_source,
            }
        )

    Path(args.manifest).parent.mkdir(parents=True, exist_ok=True)
    Path(args.manifest).write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"generated {len(manifest)} harnesses -> {out}")
    if skipped:
        print(f"skipped {len(skipped)}:")
        for item in skipped:
            print(" ", item)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
