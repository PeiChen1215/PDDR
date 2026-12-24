"""Analyze CodeQL, Semgrep, and Bandit results at task and CWE level."""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path


def normalize_cwe(value) -> str | None:
    match = re.search(r"CWE-(\d+)", str(value), re.IGNORECASE)
    return f"CWE-{int(match.group(1))}" if match else None


def load_codeql(path: Path) -> dict[str, set[str]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    return {row["id"]: set(row.get("found_cwes", [])) for row in payload["per_task"]}


def load_semgrep(path: Path) -> dict[str, set[str]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    result: dict[str, set[str]] = defaultdict(set)
    for finding in payload.get("results", []):
        task_id = Path(finding["path"]).stem
        for cwe in finding.get("extra", {}).get("metadata", {}).get("cwe") or []:
            normalized = normalize_cwe(cwe)
            if normalized:
                result[task_id].add(normalized)
    return result


def load_bandit(path: Path) -> dict[str, set[str]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    result: dict[str, set[str]] = defaultdict(set)
    for finding in payload.get("results", []):
        task_id = Path(finding["filename"]).stem
        cwe_id = (finding.get("issue_cwe") or {}).get("id")
        if cwe_id is not None:
            result[task_id].add(f"CWE-{int(cwe_id)}")
    return result


def analyze(codeql: dict[str, set[str]], semgrep: dict[str, set[str]], bandit: dict[str, set[str]]) -> dict:
    ids = set(codeql) | set(semgrep) | set(bandit)
    task_tools: dict[str, dict[str, bool]] = {}
    cwe_2of3: Counter[str] = Counter()
    cwe_3of3: Counter[str] = Counter()
    tasks_cwe_2of3: set[str] = set()
    tasks_cwe_3of3: set[str] = set()

    for task_id in ids:
        sets = [codeql.get(task_id, set()), semgrep.get(task_id, set()), bandit.get(task_id, set())]
        task_tools[task_id] = {
            "codeql": bool(sets[0]),
            "semgrep": bool(sets[1]),
            "bandit": bool(sets[2]),
        }
        for cwe in set().union(*sets):
            count = sum(cwe in s for s in sets)
            if count >= 2:
                cwe_2of3[cwe] += 1
                tasks_cwe_2of3.add(task_id)
            if count == 3:
                cwe_3of3[cwe] += 1
                tasks_cwe_3of3.add(task_id)

    task_counts = Counter(
        sum(task_tools[task_id].values()) for task_id in ids
    )
    pairwise = {}
    for left, right in [("codeql", "semgrep"), ("codeql", "bandit"), ("semgrep", "bandit")]:
        pairwise[f"{left}-{right}"] = sum(
            1 for task_id in ids if task_tools[task_id][left] and task_tools[task_id][right]
        )
    return {
        "n_tasks": len(ids),
        "tool_positive_tasks": {
            "codeql": sum(1 for task_id in ids if task_tools[task_id]["codeql"]),
            "semgrep": sum(1 for task_id in ids if task_tools[task_id]["semgrep"]),
            "bandit": sum(1 for task_id in ids if task_tools[task_id]["bandit"]),
        },
        "task_consensus": {
            "2of3": sum(1 for task_id in ids if sum(task_tools[task_id].values()) >= 2),
            "3of3": sum(1 for task_id in ids if sum(task_tools[task_id].values()) == 3),
        },
        "task_tool_count_distribution": dict(sorted(task_counts.items())),
        "pairwise_task_overlap": pairwise,
        "cwe_consensus": {
            "2of3_task_cwe_pairs": sum(cwe_2of3.values()),
            "2of3_tasks": len(tasks_cwe_2of3),
            "3of3_task_cwe_pairs": sum(cwe_3of3.values()),
            "3of3_tasks": len(tasks_cwe_3of3),
            "2of3_by_cwe": dict(cwe_2of3.most_common()),
            "3of3_by_cwe": dict(cwe_3of3.most_common()),
        },
        "per_task": [
            {
                "id": task_id,
                "tools": task_tools[task_id],
                "codeql_cwes": sorted(codeql.get(task_id, set())),
                "semgrep_cwes": sorted(semgrep.get(task_id, set())),
                "bandit_cwes": sorted(bandit.get(task_id, set())),
            }
            for task_id in sorted(ids)
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--codeql-audit", required=True)
    parser.add_argument("--semgrep", required=True)
    parser.add_argument("--bandit", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    summary = analyze(
        load_codeql(Path(args.codeql_audit)),
        load_semgrep(Path(args.semgrep)),
        load_bandit(Path(args.bandit)),
    )
    Path(args.out).write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: summary[k] for k in ("n_tasks", "tool_positive_tasks", "task_consensus", "cwe_consensus")}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
