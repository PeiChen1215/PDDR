"""Select 20 MVP candidates from the 771-task pool.

Strategy:
- one task from each of the 17 CWE;
- three extra tasks from the highest-frequency CWEs;
- deterministic random seed;
- prefer tasks whose vulnerable/patched ground truth both parse as Python.

Run from the repository root:
    python scripts/select_mvp_candidates.py
"""
from __future__ import annotations

import ast
import json
import random
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POOL = ROOT / "data" / "processed" / "pool_771.jsonl"
OUT = ROOT / "data" / "mvp" / "candidates.jsonl"
SEED = 20261222
EXTRA_CWES = ["CWE-22", "CWE-79", "CWE-732"]


def parseable(code: str) -> bool:
    try:
        ast.parse(code)
        return True
    except Exception:
        return False


def main() -> int:
    items = [json.loads(line) for line in POOL.read_text(encoding="utf-8").splitlines() if line.strip()]
    by_cwe: dict[str, list[dict]] = defaultdict(list)
    for item in items:
        gt = item["ground_truth"]
        if parseable(gt["vulnerable_full"]) and parseable(gt["patched_full"]):
            by_cwe[item["cwe"]].append(item)

    rng = random.Random(SEED)
    selected: list[dict] = []
    used: set[str] = set()

    for cwe in sorted(by_cwe):
        choices = sorted(by_cwe[cwe], key=lambda x: x["id"])
        pick = rng.choice(choices)
        rec = dict(pick)
        rec["mvp_selection"] = {
            "reason": "one_per_cwe",
            "seed": SEED,
            "audit_status": "pending",
        }
        selected.append(rec)
        used.add(pick["id"])

    for cwe in EXTRA_CWES:
        choices = [x for x in sorted(by_cwe[cwe], key=lambda x: x["id"]) if x["id"] not in used]
        pick = rng.choice(choices)
        rec = dict(pick)
        rec["mvp_selection"] = {
            "reason": "extra_high_frequency_cwe",
            "seed": SEED,
            "audit_status": "pending",
        }
        selected.append(rec)
        used.add(pick["id"])

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8") as f:
        for item in selected:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")

    print(f"written {len(selected)} candidates -> {OUT}")
    for item in selected:
        print(
            f"{item['id']}  {item['cwe']:7}  {item['function_name']:35}  "
            f"{item['mvp_selection']['reason']}"
        )
    print(f"unique CWE: {len({x['cwe'] for x in selected})}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
