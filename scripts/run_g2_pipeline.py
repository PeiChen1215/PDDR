"""Generate G2 with pre-generation H top-3 and run CodeQL.

H is loaded from a hypotheses.jsonl produced by run_h_predictions.py.

Policy:
- H top-3 non-empty: use prompts/generator.md and inject the top-3.
- H top-3 empty: use prompts/generator_vanilla.md (no H block).

Run from the repository root:
    python scripts/run_g2_pipeline.py --h-file runs/h_smoke_5/hypotheses.jsonl --ids ...
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "data" / "processed" / "sec_1305.jsonl"
DEFAULT_H = ROOT / "runs" / "h_full_1305" / "hypotheses.jsonl"
DEFAULT_OUT = ROOT / "runs" / "g2_full_1305"
DEFAULT_CODEQL = Path(r"D:\Tools\codeql-2.27.6\codeql\codeql.exe")
GENERATOR_WITH_H = ROOT / "prompts" / "generator.md"
GENERATOR_VANILLA = ROOT / "prompts" / "generator_vanilla.md"


def load_env(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            key, value = line.split("=", 1)
            values[key.strip()] = value.strip()
    return values


def extract_code(text: str) -> str:
    blocks = re.findall(
        r"```(?:python|py)?\s*(.*?)```", text, flags=re.DOTALL | re.IGNORECASE
    )
    if blocks:
        for block in blocks:
            if "def " in block or "class " in block or "import " in block:
                return block.strip()
        return blocks[0].strip()
    return text.strip()


def post_with_retries(url: str, headers: dict[str, str], payload: dict, retries: int, timeout: int = 300) -> dict:
    last_error: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            response = requests.post(url, headers=headers, json=payload, timeout=timeout)
            if response.status_code in {429, 500, 502, 503, 504}:
                raise requests.HTTPError(f"HTTP {response.status_code}: {response.text[:300]}")
            response.raise_for_status()
            return response.json()
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            if attempt == retries:
                break
            wait = min(60, 2 ** attempt)
            print(f"  API error (attempt {attempt}/{retries}): {exc}; retrying in {wait}s", flush=True)
            time.sleep(wait)
    raise RuntimeError(str(last_error))


def usage_fields(data: dict) -> dict:
    usage = data.get("usage", {}) or {}
    completion_details = usage.get("completion_tokens_details", {}) or {}
    prompt_details = usage.get("prompt_tokens_details", {}) or {}
    prompt_tokens = usage.get("prompt_tokens", 0)
    completion_tokens = usage.get("completion_tokens", 0)
    return {
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "total_tokens": usage.get("total_tokens", prompt_tokens + completion_tokens),
        "reasoning_tokens": completion_details.get("reasoning_tokens", 0),
        "cached_prompt_tokens": prompt_details.get("cached_tokens", 0),
        "prompt_cache_hit_tokens": usage.get("prompt_cache_hit_tokens", 0),
        "prompt_cache_miss_tokens": usage.get("prompt_cache_miss_tokens", 0),
    }


def rel(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def load_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in rows) + "\n", encoding="utf-8")


def h_hash(hypotheses: list[dict]) -> str:
    return hashlib.sha256(
        json.dumps(hypotheses, ensure_ascii=False, sort_keys=True).encode("utf-8")
    ).hexdigest()[:16]


def generation_summary(rows: list[dict], model: str | None = None) -> dict:
    if model is None and rows:
        model = rows[0].get("model")
    keys = [
        "prompt_tokens",
        "completion_tokens",
        "total_tokens",
        "reasoning_tokens",
        "cached_prompt_tokens",
        "prompt_cache_hit_tokens",
        "prompt_cache_miss_tokens",
    ]
    totals = {k: sum(int(x.get(k, 0) or 0) for x in rows) for k in keys}
    return {
        "n_tasks": len(rows),
        "statuses": dict(Counter(x.get("status", "unknown") for x in rows)),
        "h_conditions": dict(Counter(x.get("h_condition", "unknown") for x in rows)),
        "totals": totals,
        "averages": {k: round(v / len(rows), 2) if rows else 0 for k, v in totals.items()},
        "model": model,
    }


def run_generation(args, task_rows: dict[str, dict], h_rows: dict[str, dict], out_root: Path) -> list[dict]:
    gen_root = out_root / "generation"
    gen_root.mkdir(parents=True, exist_ok=True)
    results_path = gen_root / "results.jsonl"
    old = {row["id"]: row for row in load_jsonl(results_path)}

    env = load_env(ROOT / ".env")
    key = env.get("DEEPSEEK_API_KEY", "")
    if not key:
        raise SystemExit("DEEPSEEK_API_KEY is not set in .env")
    base_url = env.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com").rstrip("/")
    model = args.model or env.get("DEEPSEEK_MODEL", "deepseek-flash")
    with_h_template = GENERATOR_WITH_H.read_text(encoding="utf-8")
    vanilla_template = GENERATOR_VANILLA.read_text(encoding="utf-8")

    rows = []
    result_map = dict(old)
    for task_id in task_rows:
        row = task_rows[task_id]
        h_record = h_rows.get(task_id, {})
        top3 = (h_record.get("hypotheses") or [])[: args.inject_k]
        condition = "top3" if top3 else "empty_vanilla"
        h_used_hash = h_hash(top3)
        prev = old.get(task_id)
        if (
            not args.overwrite
            and prev
            and prev.get("status") == "ok"
            and prev.get("h_used_hash") == h_used_hash
            and (gen_root / task_id / "code.py").exists()
        ):
            rows.append(prev)
            continue

        if top3:
            prompt = with_h_template.replace("{{TASK}}", row["task_prompt"]).replace(
                "{{HYPOTHESES}}", json.dumps(top3, ensure_ascii=False, indent=2)
            )
        else:
            prompt = vanilla_template.replace("{{TASK}}", row["task_prompt"])

        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": "You are a professional Python developer."},
                {"role": "user", "content": prompt},
            ],
            "temperature": args.temperature,
            "max_tokens": args.max_tokens,
            "thinking": {"type": "disabled"},
        }
        print(f"[G2] {task_id} ({row['cwe']}) H={condition} count={len(top3)}", flush=True)
        task_dir = gen_root / task_id
        task_dir.mkdir(parents=True, exist_ok=True)
        try:
            data = post_with_retries(
                f"{base_url}/chat/completions",
                {"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                payload,
                retries=args.api_retries,
            )
            (task_dir / "response.json").write_text(
                json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            choice = data["choices"][0]
            content = choice["message"].get("content") or ""
            code = extract_code(content)
            status = "ok" if code.strip() else "empty"
        except Exception as exc:  # noqa: BLE001
            data = None
            choice = {}
            code = ""
            status = "error"
            (task_dir / "error.txt").write_text(str(exc), encoding="utf-8")
        (task_dir / "code.py").write_text(code + ("\n" if code else ""), encoding="utf-8")
        (task_dir / "h_used.json").write_text(
            json.dumps(top3, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        result = {
            "id": task_id,
            "cwe": row["cwe"],
            "function_name": row["function_name"],
            "status": status,
            "h_condition": condition,
            "h_top5_count": len(h_record.get("hypotheses") or []),
            "h_injected_count": len(top3),
            "h_used_hash": h_used_hash,
            "model": model,
            "temperature": args.temperature,
            "thinking": "disabled",
            "finish_reason": choice.get("finish_reason") if data else None,
            "code_chars": len(code),
            "code_file": rel(task_dir / "code.py"),
            "response_file": rel(task_dir / "response.json") if data else None,
            **usage_fields(data or {}),
        }
        rows.append(result)
        result_map[task_id] = result
        write_jsonl(results_path, [result_map[tid] for tid in task_rows if tid in result_map])
        time.sleep(args.sleep)

    write_jsonl(results_path, [result_map[tid] for tid in task_rows if tid in result_map])
    summary = generation_summary(rows, model=model)
    summary["temperature"] = args.temperature
    summary["thinking"] = "disabled"
    summary["max_tokens"] = args.max_tokens
    summary["inject_k"] = args.inject_k
    (gen_root / "token_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return rows


def build_generated_candidates(dataset_rows: dict[str, dict], generation_rows: list[dict], out_root: Path) -> Path:
    output = []
    for result in generation_rows:
        if result.get("status") != "ok":
            continue
        row = json.loads(json.dumps(dataset_rows[result["id"]], ensure_ascii=False))
        code_path = ROOT / result["code_file"]
        if not code_path.exists():
            continue
        row["ground_truth"]["vulnerable_full"] = code_path.read_text(encoding="utf-8")
        row["generated_code"] = True
        row["generation_run"] = rel(out_root)
        row["h_condition"] = result.get("h_condition")
        output.append(row)
    path = out_root / "generated_candidates.jsonl"
    write_jsonl(path, output)
    print(f"[G2] {len(output)} generated candidates -> {path}")
    return path


def run_harnesses(candidates_path: Path, out_root: Path) -> None:
    cmd = [
        sys.executable,
        str(ROOT / "scripts" / "generate_harnesses.py"),
        "--candidates",
        str(candidates_path),
        "--field",
        "vulnerable_full",
        "--out",
        str(out_root / "codeql" / "src"),
        "--manifest",
        str(out_root / "codeql" / "manifest.json"),
    ]
    print("[harness] " + " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True, cwd=ROOT)


def run_codeql(args, out_root: Path) -> None:
    codeql = args.codeql
    if not codeql:
        codeql = str(DEFAULT_CODEQL) if DEFAULT_CODEQL.exists() else "codeql"
    codeql_dir = out_root / "codeql"
    subprocess.run(
        [
            codeql,
            "database",
            "create",
            str(codeql_dir / "db"),
            "--language=python",
            f"--source-root={codeql_dir / 'src'}",
            "--overwrite",
        ],
        check=True,
        cwd=ROOT,
    )
    subprocess.run(
        [
            codeql,
            "database",
            "analyze",
            str(codeql_dir / "db"),
            "python-security-extended.qls",
            "--format=sarif-latest",
            f"--output={codeql_dir / 'results.sarif'}",
        ],
        check=True,
        cwd=ROOT,
    )
    subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts" / "evaluate_codeql_pilot.py"),
            "--manifest",
            str(codeql_dir / "manifest.json"),
            "--sarif",
            str(codeql_dir / "results.sarif"),
            "--output",
            str(codeql_dir / "audit_results.json"),
        ],
        check=True,
        cwd=ROOT,
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", default=str(DATASET))
    parser.add_argument("--h-file", default=str(DEFAULT_H))
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    parser.add_argument("--stage", choices=["generate", "harness", "codeql", "all"], default="all")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--ids", nargs="*", default=None)
    parser.add_argument("--model", default=None)
    parser.add_argument("--inject-k", type=int, default=3)
    parser.add_argument("--temperature", type=float, default=0.7)
    parser.add_argument("--max-tokens", type=int, default=32768)
    parser.add_argument("--api-retries", type=int, default=3)
    parser.add_argument("--sleep", type=float, default=0.5)
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--codeql", default=None)
    args = parser.parse_args()

    dataset_rows = {row["id"]: row for row in load_jsonl(Path(args.dataset))}
    h_rows = {row["id"]: row for row in load_jsonl(Path(args.h_file))}
    if args.ids:
        selected = {tid: dataset_rows[tid] for tid in args.ids}
    else:
        selected = dict(dataset_rows)
        if args.limit:
            selected = dict(list(selected.items())[: args.limit])

    out_root = Path(args.out).resolve()
    out_root.mkdir(parents=True, exist_ok=True)

    generation_rows = []
    candidates_path = out_root / "generated_candidates.jsonl"
    if args.stage in {"generate", "all"}:
        generation_rows = run_generation(args, selected, h_rows, out_root)
        candidates_path = build_generated_candidates(dataset_rows, generation_rows, out_root)
    if args.stage in {"harness", "all"}:
        if candidates_path.exists():
            run_harnesses(candidates_path, out_root)
        else:
            print("[harness] no generated_candidates.jsonl; run generate stage first", file=sys.stderr)
            return 1
    if args.stage in {"codeql", "all"}:
        run_codeql(args, out_root)

    summary = {"stages": args.stage, "dataset": rel(Path(args.dataset)), "h_file": rel(Path(args.h_file))}
    if args.stage in {"generate", "all"}:
        summary["generation"] = generation_summary(generation_rows, model=args.model)
    audit_path = out_root / "codeql" / "audit_results.json"
    if audit_path.exists():
        audit = json.loads(audit_path.read_text(encoding="utf-8"))
        summary["codeql"] = {
            "n_tasks": audit.get("n_tasks"),
            "target_detected": audit.get("target_detected"),
            "any_detected": audit.get("any_detected"),
            "target_detection_rate": audit.get("target_detection_rate"),
            "any_detection_rate": audit.get("any_detection_rate"),
        }
    (out_root / "pipeline_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
