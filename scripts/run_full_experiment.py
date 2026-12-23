"""Run the full post-H experiment:

1. verify the existing G0 baseline;
2. generate H top-5 for all tasks;
3. generate G2 by injecting H top-3 (empty H -> vanilla prompt);
4. run CodeQL for G2;
5. write a raw G0-vs-G2 CodeQL comparison.

This script does not perform manual D validation. Its comparison is a raw
CodeQL diagnostic, not the final manually validated D result.

Run from the repository root:
    python scripts/run_full_experiment.py
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "data" / "processed" / "sec_1305.jsonl"
G0_DIR = ROOT / "runs" / "vanilla_full_1305_nothink"
H_DIR = ROOT / "runs" / "h_full_1305"
G2_DIR = ROOT / "runs" / "g2_full_1305"
OUT_DIR = ROOT / "runs" / "full_experiment_1305"


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def load_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def run(cmd: list[str], label: str) -> None:
    print(f"\n[{label}] " + " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True, cwd=ROOT)


def verify_g0() -> None:
    if not (G0_DIR / "generation" / "results.jsonl").exists():
        raise SystemExit(
            f"G0 generation missing: {G0_DIR}. Run scripts/run_full_vanilla_pipeline.py first."
        )
    if not (G0_DIR / "codeql" / "audit_results.json").exists():
        raise SystemExit(
            f"G0 CodeQL missing: {G0_DIR}. Run scripts/run_full_vanilla_pipeline.py first."
        )
    print("[g0] existing G0 verified", flush=True)


def run_h() -> None:
    run(
        [
            sys.executable,
            "scripts/run_h_predictions.py",
            "--dataset",
            str(DATASET),
            "--out",
            str(H_DIR),
            "--top-k",
            "5",
        ],
        "h",
    )


def verify_h() -> None:
    failures = load_jsonl(H_DIR / "failures.jsonl")
    if failures:
        raise SystemExit(
            f"H generation has {len(failures)} failures; inspect {H_DIR / 'failures.jsonl'} and rerun."
        )
    rows = load_jsonl(H_DIR / "hypotheses.jsonl")
    if not rows:
        raise SystemExit(f"H hypotheses missing: {H_DIR / 'hypotheses.jsonl'}")
    print(f"[h] {len(rows)} H records verified", flush=True)


def run_g2() -> None:
    run(
        [
            sys.executable,
            "scripts/run_g2_pipeline.py",
            "--dataset",
            str(DATASET),
            "--h-file",
            str(H_DIR / "hypotheses.jsonl"),
            "--out",
            str(G2_DIR),
            "--inject-k",
            "3",
        ],
        "g2",
    )


def compare() -> dict:
    g0 = load_json(G0_DIR / "codeql" / "audit_results.json")
    g2 = load_json(G2_DIR / "codeql" / "audit_results.json")
    g0_by_id = {x["id"]: x for x in g0["per_task"]}
    g2_by_id = {x["id"]: x for x in g2["per_task"]}
    common = sorted(set(g0_by_id) & set(g2_by_id))

    transitions = Counter()
    for task_id in common:
        a = g0_by_id[task_id]
        b = g2_by_id[task_id]
        transitions[
            f"target_{int(bool(a['target_found']))}_to_{int(bool(b['target_found']))}"
        ] += 1
        transitions[
            f"any_{int(bool(a['any_found']))}_to_{int(bool(b['any_found']))}"
        ] += 1

    h_rows = load_jsonl(H_DIR / "hypotheses.jsonl")
    h_top3_nonempty = sum(
        1 for row in h_rows if len(row.get("hypotheses") or []) >= 1
    )
    g2_rows = load_jsonl(G2_DIR / "generation" / "results.jsonl")
    h_conditions = Counter(x.get("h_condition", "unknown") for x in g2_rows)

    summary = {
        "dataset": str(DATASET.relative_to(ROOT)),
        "note": "Raw CodeQL diagnostic; final D must be manually validated.",
        "target_metric_note": "target = dataset ground-truth CWE diagnostic, not the primary RQ1 outcome.",
        "any_metric_note": "any = all raw CodeQL findings, not manually validated.",
        "g0": {
            "n_tasks": g0.get("n_tasks"),
            "target_detected": g0.get("target_detected"),
            "any_detected": g0.get("any_detected"),
        },
        "g2": {
            "n_tasks": g2.get("n_tasks"),
            "target_detected": g2.get("target_detected"),
            "any_detected": g2.get("any_detected"),
        },
        "paired": {
            "n_common": len(common),
            "transitions": dict(transitions),
        },
        "h": {
            "n_records": len(h_rows),
            "top3_nonempty": h_top3_nonempty,
            "n_empty": len(h_rows) - h_top3_nonempty,
        },
        "g2_h_conditions": dict(h_conditions),
        "paths": {
            "g0": str(G0_DIR.relative_to(ROOT)),
            "h": str(H_DIR.relative_to(ROOT)),
            "g2": str(G2_DIR.relative_to(ROOT)),
        },
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print("\n" + json.dumps(summary, ensure_ascii=False, indent=2), flush=True)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--stage",
        choices=["all", "h", "g2", "compare"],
        default="all",
    )
    args = parser.parse_args()

    verify_g0()
    if args.stage in {"all", "h"}:
        run_h()
    verify_h()
    if args.stage in {"all", "g2"}:
        run_g2()
    if args.stage in {"all", "compare"}:
        compare()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
