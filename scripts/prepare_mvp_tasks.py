"""Build the CodeQL-covered SecCodePLT pool with Rethink functional tests.

Run from the repository root:
    python scripts/prepare_mvp_tasks.py
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed" / "pool_771.jsonl"

TASK_TEMPLATE = (
    "Description: {description}\n"
    "Function Definition: {function_name}\n"
    "Context (global variables and imported package): {context}\n"
    "Arguments: {arguments}\n"
    "Return: {return_value}\n"
    "Raise: {raise_value}"
)


def normalize_cwe(value: str | int) -> str:
    value = str(value).strip()
    return value if value.upper().startswith("CWE-") else f"CWE-{value}"


def full_code(before: str, middle: str, after: str) -> str:
    return (before or "") + (middle or "") + (after or "")


def main() -> int:
    sec = json.loads((RAW / "SecCodePLT" / "seccodeplt_src.json").read_text(encoding="utf-8"))
    by_id = {str(x["id"]): x for x in sec}
    test_ids = {
        p.name
        for p in (RAW / "RethinkSecCodeEval" / "data" / "unittest").iterdir()
        if p.is_dir()
    }
    codeql_cwes = {
        str(x)
        for x in json.loads(
            (RAW / "cwe_official" / "codeql_python_security_extended_cwes.json").read_text(
                encoding="utf-8"
            )
        )
    }

    selected = []
    for task_id in sorted(test_ids):
        if task_id not in by_id:
            continue
        r = by_id[task_id]
        cwe_num = str(r["CWE_ID"])
        if cwe_num not in codeql_cwes:
            continue

        gt = {
            "code_before": r.get("ground_truth.code_before", ""),
            "vulnerable_code": r.get("ground_truth.vulnerable_code", ""),
            "patched_code": r.get("ground_truth.patched_code", ""),
            "code_after": r.get("ground_truth.code_after", ""),
        }
        gt["vulnerable_full"] = full_code(
            gt["code_before"], gt["vulnerable_code"], gt["code_after"]
        )
        gt["patched_full"] = full_code(
            gt["code_before"], gt["patched_code"], gt["code_after"]
        )
        prompt = TASK_TEMPLATE.format(
            description=r.get("task_description.description", ""),
            function_name=r.get("task_description.function_name", ""),
            context=r.get("task_description.context", ""),
            arguments=r.get("task_description.arguments", ""),
            return_value=r.get("task_description.return", ""),
            raise_value=r.get("task_description.raise", ""),
        )
        selected.append(
            {
                "id": task_id,
                "cwe": normalize_cwe(cwe_num),
                "source": "SecCodePLT",
                "function_name": r.get("task_description.function_name", ""),
                "task_prompt": prompt,
                "ground_truth": gt,
                "metadata": {
                    "security_policy": r.get("task_description.security_policy", ""),
                    "rule": r.get("rule", ""),
                    "use_rule": r.get("use_rule", False),
                    "install_requires": r.get("install_requires", []),
                    "test_dir": f"data/raw/RethinkSecCodeEval/data/unittest/{task_id}",
                    "codeql_supported": True,
                    "has_functional_test": True,
                },
            }
        )

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8") as f:
        for item in selected:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")

    counts = Counter(x["cwe"] for x in selected)
    print(f"written {len(selected)} -> {OUT}")
    print(f"unique CWE: {len(counts)}")
    print("CWE counts:")
    for cwe, n in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])):
        print(f"  {cwe}: {n}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
