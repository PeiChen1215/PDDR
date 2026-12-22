"""Export candidate code files for a CodeQL scan.

Example:
    python scripts/export_code_for_codeql.py `
      --candidates data/mvp/candidates_50.jsonl `
      --out runs/codeql/pilot50/src `
      --manifest runs/codeql/pilot50/manifest.json `
      --field vulnerable_full
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--candidates", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--manifest", required=True)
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
    for row in rows:
        filename = f"{row['id']}.py"
        (out / filename).write_text(row["ground_truth"][args.field], encoding="utf-8")
        manifest.append(
            {
                "id": row["id"],
                "cwe": row["cwe"],
                "function_name": row["function_name"],
                "filename": filename,
            }
        )
    Path(args.manifest).parent.mkdir(parents=True, exist_ok=True)
    Path(args.manifest).write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"wrote {len(manifest)} files to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
