"""Build the final clean 57-task PDDR candidate set.

Criteria:
- CodeQL + harness detects the dataset target CWE on vulnerable code;
- CodeQL + harness does not detect the target CWE on patched code;
- Rethink patched functional test matches ground truth.
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CANDIDATES = ROOT / "data" / "mvp" / "candidates_200.jsonl"
V_AUDIT = ROOT / "runs" / "codeql" / "pilot200_harness" / "audit_results.json"
P_AUDIT = ROOT / "runs" / "codeql" / "pilot200_harness_patched" / "audit_results.json"
RETHINK = ROOT / "runs" / "rethink" / "pilot200" / "patched" / "results" / "patched_comparison.json"
OUT = ROOT / "data" / "mvp" / "clean_57.jsonl"


def main() -> int:
    candidates = {
        row["id"]: row
        for row in (
            json.loads(line)
            for line in CANDIDATES.read_text(encoding="utf-8").splitlines()
            if line.strip()
        )
    }
    v_audit = {x["id"]: x for x in json.loads(V_AUDIT.read_text(encoding="utf-8"))["per_task"]}
    p_audit = {x["id"]: x for x in json.loads(P_AUDIT.read_text(encoding="utf-8"))["per_task"]}
    rethink = {
        x["task_id"]: x
        for x in json.loads(RETHINK.read_text(encoding="utf-8"))["comparisons"]
    }

    clean = []
    for task_id, cand in candidates.items():
        v = v_audit[task_id]
        p = p_audit[task_id]
        r = rethink[task_id]
        if not (v["target_found"] and not p["target_found"] and r["task_status"] == "success"):
            continue
        rec = dict(cand)
        rec["split"] = "clean_57"
        rec["audit"] = {
            "codeql_vulnerable_target_found": v["target_found"],
            "codeql_patched_target_found": p["target_found"],
            "codeql_vulnerable_found_cwes": v["found_cwes"],
            "codeql_patched_found_cwes": p["found_cwes"],
            "codeql_vulnerable_n_findings": v["n_findings"],
            "codeql_patched_n_findings": p["n_findings"],
            "rethink_task_status": r["task_status"],
            "rethink_matches": r.get("matches"),
            "rethink_mismatches": r.get("mismatches"),
        }
        clean.append(rec)

    OUT.write_text(
        "\n".join(json.dumps(x, ensure_ascii=False) for x in clean) + "\n",
        encoding="utf-8",
    )
    counts = Counter(x["cwe"] for x in clean)
    print(f"clean tasks: {len(clean)}")
    print(f"CWE distribution: {dict(sorted(counts.items()))}")
    print(f"written: {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
