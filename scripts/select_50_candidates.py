"""Select 50 stratified candidates from the 771-task pool.

Strategy:
- 3 tasks per CWE, except one CWE (CWE-200) with 2, to get exactly 50;
- deterministic random seed;
- only tasks whose vulnerable/patched ground truth parse as Python.

Run from the repository root:
    python scripts/select_50_candidates.py
"""
from __future__ import annotations

import ast
import json
import random
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POOL = ROOT / "data" / "processed" / "pool_771.jsonl"
OUT = ROOT / "data" / "mvp" / "candidates_50.jsonl"
SEED = 20261222
SPECIAL_CWE = "CWE-200"


def parseable(code: str) -> bool:
    try:
        ast.parse(code)
        return True
    except Exception:
        return False


def main() -> int:
    items = [
        json.loads(line)
        for line in POOL.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    by_cwe: dict[str, list[dict]] = defaultdict(list)
    for item in items:
        gt = item["ground_truth"]
        if parseable(gt["vulnerable_full"]) and parseable(gt["patched_full"]):
            by_cwe[item["cwe"]].append(item)

    rng = random.Random(SEED)
    selected: list[dict] = []
    for cwe in sorted(by_cwe):
        choices = sorted(by_cwe[cwe], key=lambda x: x["id"])
        k = 2 if cwe == SPECIAL_CWE else 3
        picks = rng.sample(choices, min(k, len(choices)))
        for pick in picks:
            rec = dict(pick)
            rec["mvp_selection"] = {
                "reason": f"stratified_{k}_per_cwe",
                "seed": SEED,
                "audit_status": "pending",
            }
            selected.append(rec)

    if len(selected) != 50:
        raise SystemExit(f"expected 50, got {len(selected)}")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8") as f:
        for item in selected:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")

    print(f"written {len(selected)} candidates -> {OUT}")
    print(f"unique CWE: {len({x['cwe'] for x in selected})}")
    for cwe in sorted({x["cwe"] for x in selected}):
        print(f"  {cwe}: {sum(1 for x in selected if x['cwe'] == cwe)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
