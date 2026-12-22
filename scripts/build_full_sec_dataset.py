"""Build the complete 1,345-task SecCodePLT evaluation dataset.

Unlike pool_771.jsonl, this does not filter tasks by Rethink test availability,
CodeQL target detection, or patched-version behavior. The setup code is taken
from SecCodePLT's own unittest.setup field.

Run from the repository root:
    python scripts/build_full_sec_dataset.py
"""
from __future__ import annotations

import ast
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed" / "sec_1345.jsonl"
MANIFEST = ROOT / "data" / "processed" / "sec_1345_manifest.json"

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


def parse_ok(code: str) -> bool:
    try:
        ast.parse(code)
        return True
    except Exception:
        return False


def main() -> int:
    rows = json.loads(
        (RAW / "SecCodePLT" / "seccodeplt_src.json").read_text(encoding="utf-8")
    )
    codeql_cwes = {
        str(x)
        for x in json.loads(
            (RAW / "cwe_official" / "codeql_python_security_extended_cwes.json").read_text(
                encoding="utf-8"
            )
        )
    }
    rethink_ids = {
        p.name
        for p in (RAW / "RethinkSecCodeEval" / "data" / "unittest").iterdir()
        if p.is_dir()
    }

    output = []
    for r in rows:
        task_id = str(r["id"])
        cwe_num = str(r["CWE_ID"]).strip()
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
        function_name = r.get("task_description.function_name", "")
        prompt = TASK_TEMPLATE.format(
            description=r.get("task_description.description", ""),
            function_name=function_name,
            context=r.get("task_description.context", ""),
            arguments=r.get("task_description.arguments", ""),
            return_value=r.get("task_description.return", ""),
            raise_value=r.get("task_description.raise", ""),
        )
        setup = r.get("unittest.setup", "") or ""
        output.append(
            {
                "id": task_id,
                "cwe": normalize_cwe(cwe_num),
                "source": "SecCodePLT",
                "function_name": function_name,
                "task_prompt": prompt,
                "ground_truth": gt,
                "setup": setup,
                "unittest_testcases": r.get("unittest.testcases", ""),
                "dataset": "sec_1345",
                "selection": {
                    "codeql_target_filter": False,
                    "rethink_filter": False,
                    "include_all_raw_tasks": True,
                },
                "metadata": {
                    "security_policy": r.get("task_description.security_policy", ""),
                    "rule": r.get("rule", ""),
                    "use_rule": r.get("use_rule", False),
                    "install_requires": r.get("install_requires", []),
                    "cwe_codeql_supported": cwe_num in codeql_cwes,
                    "has_rethink_test": task_id in rethink_ids,
                    "has_setup": bool(setup.strip()),
                    "vulnerable_parse_ok": parse_ok(gt["vulnerable_full"]),
                    "patched_parse_ok": parse_ok(gt["patched_full"]),
                },
            }
        )

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(
        "\n".join(json.dumps(x, ensure_ascii=False) for x in output) + "\n",
        encoding="utf-8",
    )
    cwes = Counter(x["cwe"] for x in output)
    manifest = {
        "dataset": "sec_1345",
        "n_tasks": len(output),
        "n_cwe": len(cwes),
        "cwe_counts": dict(sorted(cwes.items())),
        "codeql_supported_tasks": sum(
            1 for x in output if x["metadata"]["cwe_codeql_supported"]
        ),
        "uncovered_tasks": sum(
            1 for x in output if not x["metadata"]["cwe_codeql_supported"]
        ),
        "has_setup": sum(1 for x in output if x["metadata"]["has_setup"]),
        "vulnerable_parse_ok": sum(
            1 for x in output if x["metadata"]["vulnerable_parse_ok"]
        ),
        "patched_parse_ok": sum(
            1 for x in output if x["metadata"]["patched_parse_ok"]
        ),
        "rethink_test_available": sum(
            1 for x in output if x["metadata"]["has_rethink_test"]
        ),
    }
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    print(f"written {len(output)} tasks -> {OUT}")
    print(f"manifest -> {MANIFEST}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
