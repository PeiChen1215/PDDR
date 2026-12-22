"""Select 200 stratified candidates from the 771-task pool.

Strategy:
- 17 CWEs: CWE-400 gets 10, CWE-200 and CWE-1333 get 11, the other 14 get 12;
- total = 4*11 + 13*12 = 200;
- deterministic random seed;
- only tasks whose vulnerable/patched ground truth parse as Python.

Run from the repository root:
    python scripts/select_200_candidates.py
"""
from __future__ import annotations

import ast
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POOL = ROOT / "data" / "processed" / "pool_771.jsonl"
OUT = ROOT / "data" / "mvp" / "candidates_200.jsonl"
SEED = 20261222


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

    fixed = {"CWE-400": 10, "CWE-200": 11, "CWE-1333": 11}
    rng = random.Random(SEED)
    selected: list[dict] = []
    for cwe in sorted(by_cwe):
        k = fixed.get(cwe, 12)
        choices = sorted(by_cwe[cwe], key=lambda x: x["id"])
        picks = rng.sample(choices, min(k, len(choices)))
        for pick in picks:
            rec = dict(pick)
            rec["mvp_selection"] = {
                "reason": f"stratified_{k}_per_cwe",
                "seed": SEED,
                "audit_status": "pending",
            }
            selected.append(rec)

    if len(selected) != 200:
        raise SystemExit(f"expected 200, got {len(selected)}")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8") as f:
        for item in selected:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")

    counts = Counter(x["cwe"] for x in selected)
    print(f"written {len(selected)} candidates -> {OUT}")
    print(f"unique CWE: {len(counts)}")
    print(f"fixed-quota CWEs: {fixed}")
    print(dict(sorted(counts.items())))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
