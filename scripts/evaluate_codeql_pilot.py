"""Evaluate default-CodeQL detection against the 50-task candidate manifest."""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path


def normalize_cwe_from_tag(tag: str) -> str | None:
    m = re.search(r"cwe-(\d+)", str(tag), re.IGNORECASE)
    if not m:
        return None
    return f"CWE-{int(m.group(1))}"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--sarif", required=True)
    ap.add_argument("--output", required=True)
    args = ap.parse_args()

    manifest = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
    by_file = {x["filename"]: x for x in manifest}
    target_of = {x["filename"]: x["cwe"] for x in manifest}

    sarif = json.loads(Path(args.sarif).read_text(encoding="utf-8"))
    findings = defaultdict(list)
    rules_info = {}
    for run in sarif.get("runs", []):
        rules = {}
        for rule in run.get("tool", {}).get("driver", {}).get("rules", []):
            tags = rule.get("properties", {}).get("tags", [])
            cwes = sorted({c for c in (normalize_cwe_from_tag(t) for t in tags) if c})
            rules[rule["id"]] = {"name": rule.get("name", rule["id"]), "cwes": cwes}
        rules_info.update(rules)
        for result in run.get("results", []):
            info = rules.get(result.get("ruleId"), {"name": result.get("ruleId"), "cwes": []})
            for loc in result.get("locations", []):
                uri = loc.get("physicalLocation", {}).get("artifactLocation", {}).get("uri", "")
                filename = Path(uri).name
                if filename not in by_file:
                    continue
                findings[filename].append(
                    {
                        "rule_id": result.get("ruleId"),
                        "rule_name": info["name"],
                        "rule_cwes": info["cwes"],
                        "message": result.get("message", {}).get("text", ""),
                    }
                )

    per_task = []
    for item in manifest:
        fn = item["filename"]
        fs = findings.get(fn, [])
        found_cwes = sorted({c for f in fs for c in f["rule_cwes"]})
        per_task.append(
            {
                "id": item["id"],
                "cwe": item["cwe"],
                "function_name": item["function_name"],
                "filename": fn,
                "target_found": item["cwe"] in found_cwes,
                "any_found": bool(fs),
                "found_cwes": found_cwes,
                "n_findings": len(fs),
            }
        )

    n = len(per_task)
    n_target = sum(1 for x in per_task if x["target_found"])
    n_any = sum(1 for x in per_task if x["any_found"])

    per_cwe = defaultdict(lambda: {"n": 0, "target": 0, "any": 0})
    for x in per_task:
        d = per_cwe[x["cwe"]]
        d["n"] += 1
        d["target"] += int(x["target_found"])
        d["any"] += int(x["any_found"])

    out = {
        "n_tasks": n,
        "target_detected": n_target,
        "any_detected": n_any,
        "target_detection_rate": round(100 * n_target / n, 2) if n else 0,
        "any_detection_rate": round(100 * n_any / n, 2) if n else 0,
        "per_cwe": dict(sorted(per_cwe.items())),
        "per_task": per_task,
    }
    Path(args.output).write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"tasks={n}")
    print(f"target detected={n_target}/{n} ({out['target_detection_rate']}%)")
    print(f"any detected={n_any}/{n} ({out['any_detection_rate']}%)")
    print("per CWE:")
    for cwe, d in out["per_cwe"].items():
        print(f"  {cwe}: target {d['target']}/{d['n']}, any {d['any']}/{d['n']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
