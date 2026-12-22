"""Audit the downloaded PDDR primary data.

Run from the repository root:
    python scripts/audit_data.py
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"


def main() -> int:
    sec_path = RAW / "SecCodePLT" / "seccodeplt_src.json"
    rethink = RAW / "RethinkSecCodeEval"
    unittest_dir = rethink / "data" / "unittest"
    answer_path = rethink / "data" / "answer.json"
    codeql_cwe_path = RAW / "cwe_official" / "codeql_python_security_extended_cwes.json"

    sec = json.loads(sec_path.read_text(encoding="utf-8"))
    by_id = {str(x["id"]): x for x in sec}
    cwes = {str(x["CWE_ID"]) for x in sec}
    test_ids = {p.name for p in unittest_dir.iterdir() if p.is_dir()}
    answers = json.loads(answer_path.read_text(encoding="utf-8"))
    answer_ids = {str(x["task_id"]) for x in answers}
    codeql_cwes = {str(x) for x in json.loads(codeql_cwe_path.read_text(encoding="utf-8"))}

    matched = test_ids & by_id.keys()
    codeql_test_ids = {
        i for i in matched if str(by_id[i]["CWE_ID"]) in codeql_cwes
    }
    codeql_test_cwes = {str(by_id[i]["CWE_ID"]) for i in codeql_test_ids}

    print(f"SecCodePLT tasks: {len(sec)}")
    print(f"SecCodePLT unique CWE: {len(cwes)}")
    print(f"Rethink test dirs: {len(test_ids)}")
    print(f"Rethink answer records: {len(answer_ids)}")
    print(f"Test dirs without answer: {len(test_ids - answer_ids)}")
    print(f"Answers without test dir: {len(answer_ids - test_ids)}")
    print(f"Test dirs matched to SecCodePLT: {len(matched)}")
    print(f"CodeQL-covered test tasks: {len(codeql_test_ids)}")
    print(f"CodeQL-covered CWE: {len(codeql_test_cwes)}")
    print("CodeQL-covered task IDs are the MVP pool (target 771).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
