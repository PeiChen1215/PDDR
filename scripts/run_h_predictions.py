"""Generate top-5 pre-generation vulnerability hypotheses (H) for SecCodePLT.

The model sees only task_prompt. It does not see dataset target CWE,
security_policy, rule, generated code, or CodeQL/Rethink results.

Run from the repository root:
    python scripts/run_h_predictions.py
"""
from __future__ import annotations

import argparse
import json
import re
import time
from collections import Counter
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "data" / "processed" / "sec_1305.jsonl"
PROMPT = ROOT / "prompts" / "predictor.md"
DEFAULT_OUT = ROOT / "runs" / "h_full_1305"

CWE_RE = re.compile(r"^CWE-\d+$")


def load_env(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            key, value = line.split("=", 1)
            values[key.strip()] = value.strip()
    return values


def post_with_retries(
    url: str,
    headers: dict[str, str],
    payload: dict,
    retries: int,
    timeout: int = 300,
) -> dict:
    last_error: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            response = requests.post(url, headers=headers, json=payload, timeout=timeout)
            if response.status_code in {429, 500, 502, 503, 504}:
                raise requests.HTTPError(
                    f"HTTP {response.status_code}: {response.text[:300]}"
                )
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


def normalize_cwe(value: object) -> str | None:
    text = str(value or "").strip().upper().replace("_", "-").replace(" ", "-")
    if text.startswith("CWE-"):
        text = "CWE-" + text[4:]
    elif text.isdigit():
        text = "CWE-" + text
    return text if CWE_RE.match(text) else None


def validate_hypotheses(payload: dict, top_k: int) -> tuple[list[dict], list[str], str]:
    errors: list[str] = []
    raw = payload.get("hypotheses") if isinstance(payload, dict) else None
    if not isinstance(raw, list):
        return [], ["top-level 'hypotheses' must be a list"], "invalid_schema"

    valid: list[dict] = []
    seen = set()
    for index, item in enumerate(raw):
        if not isinstance(item, dict):
            errors.append(f"hypotheses[{index}] is not an object")
            continue
        cwe = normalize_cwe(item.get("cwe"))
        if cwe is None:
            errors.append(f"hypotheses[{index}] invalid CWE: {item.get('cwe')!r}")
            continue
        source = str(item.get("source") or "").strip()
        sink = str(item.get("sink") or "").strip()
        if not source or not sink:
            errors.append(f"hypotheses[{index}] missing source/sink")
            continue
        path = item.get("path")
        if not isinstance(path, list) or not path:
            errors.append(f"hypotheses[{index}] path must be a non-empty list")
            continue
        path = [str(x) for x in path]
        confidence = item.get("confidence", 0.0)
        try:
            confidence = float(confidence)
        except (TypeError, ValueError):
            errors.append(f"hypotheses[{index}] invalid confidence: {confidence!r}")
            continue
        confidence = max(0.0, min(1.0, confidence))
        key = (cwe, source, sink)
        if key in seen:
            errors.append(f"hypotheses[{index}] duplicate mechanism")
            continue
        seen.add(key)
        valid.append(
            {
                "id": str(item.get("id") or f"H{len(valid) + 1}"),
                "cwe": cwe,
                "source": source,
                "sink": sink,
                "path": path,
                "precondition": str(item.get("precondition") or "unknown"),
                "exploit": str(item.get("exploit") or "unknown"),
                "expected_mitigation": str(item.get("expected_mitigation") or "unknown"),
                "confidence": confidence,
            }
        )

    if raw and not valid:
        return [], errors or ["no valid hypotheses"], "invalid_schema"
    if len(valid) > top_k:
        errors.append(f"truncated {len(valid)} valid hypotheses to top_k={top_k}")
        valid = valid[:top_k]
    return valid, errors, "ok" if valid or not raw else "invalid_schema"


def extract_json(text: str) -> dict:
    text = (text or "").strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip().startswith("```"):
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    return json.loads(text)


def rel(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def load_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.write_text(
        "\n".join(json.dumps(x, ensure_ascii=False) for x in rows) + "\n",
        encoding="utf-8",
    )


def summarize(rows: list[dict], top_k: int, model: str) -> dict:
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
        "hypothesis_count_distribution": dict(
            sorted(Counter(x.get("hypothesis_count", 0) for x in rows).items())
        ),
        "top_k": top_k,
        "model": model,
        "totals": totals,
        "averages": {
            k: round(v / len(rows), 2) if rows else 0 for k, v in totals.items()
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", default=str(DATASET))
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--ids", nargs="*", default=None)
    parser.add_argument("--model", default=None)
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--temperature", type=float, default=0.7)
    parser.add_argument("--max-tokens", type=int, default=32768)
    parser.add_argument("--api-retries", type=int, default=3)
    parser.add_argument("--parse-retries", type=int, default=1)
    parser.add_argument("--sleep", type=float, default=0.5)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()

    env = load_env(ROOT / ".env")
    key = env.get("DEEPSEEK_API_KEY", "")
    if not key:
        raise SystemExit("DEEPSEEK_API_KEY is not set in .env")
    base_url = env.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com").rstrip("/")
    model = args.model or env.get("DEEPSEEK_MODEL", "deepseek-flash")
    prompt_template = PROMPT.read_text(encoding="utf-8")

    dataset_rows = {
        row["id"]: row
        for row in load_jsonl(Path(args.dataset))
    }
    task_ids = list(dataset_rows)
    if args.ids:
        task_ids = args.ids
    if args.limit:
        task_ids = task_ids[: args.limit]

    out_root = Path(args.out).resolve()
    out_root.mkdir(parents=True, exist_ok=True)
    results_path = out_root / "results.jsonl"
    hypotheses_path = out_root / "hypotheses.jsonl"
    old_results = {row["id"]: row for row in load_jsonl(results_path)}
    old_hypotheses = {row["id"]: row for row in load_jsonl(hypotheses_path)}

    results = []
    result_map = dict(old_results)
    hyp_map = dict(old_hypotheses)
    for task_id in task_ids:
        row = dataset_rows[task_id]
        old = old_results.get(task_id)
        if (
            not args.overwrite
            and old
            and old.get("status") in {"ok", "empty"}
            and task_id in hyp_map
        ):
            results.append(old)
            continue

        prompt = prompt_template.replace("{{TASK}}", row["task_prompt"])
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": "You are a security analyst predicting vulnerabilities before code generation."},
                {"role": "user", "content": prompt},
            ],
            "temperature": args.temperature,
            "max_tokens": args.max_tokens,
            "thinking": {"type": "disabled"},
            "response_format": {"type": "json_object"},
        }
        print(f"[H] {task_id} ({row['cwe']})", flush=True)

        data = None
        content = ""
        status = "invalid_json"
        errors: list[str] = []
        hypotheses: list[dict] = []
        parse_attempts = 0
        for parse_attempt in range(args.parse_retries + 1):
            parse_attempts = parse_attempt + 1
            try:
                data = post_with_retries(
                    f"{base_url}/chat/completions",
                    {"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                    payload,
                    retries=args.api_retries,
                )
                choice = data["choices"][0]
                content = choice["message"].get("content") or ""
            except Exception as exc:  # noqa: BLE001
                data = None
                status = "api_error"
                errors = [f"API failed: {exc}"]
                break
            try:
                parsed = extract_json(content)
                hypotheses, errors, status = validate_hypotheses(parsed, args.top_k)
                if status == "ok" and hypotheses:
                    status = "ok"
                elif status == "ok" and not hypotheses:
                    status = "empty"
                break
            except Exception as exc:  # noqa: BLE001
                errors = [f"JSON parse failed: {exc}"]
                status = "invalid_json"
                if parse_attempt == args.parse_retries:
                    break
                print("  invalid JSON; retrying", flush=True)

        result = {
            "id": task_id,
            "function_name": row["function_name"],
            "status": status,
            "hypothesis_count": len(hypotheses),
            "valid_hypothesis_count": len(hypotheses),
            "validation_errors": errors,
            "parse_attempts": parse_attempts,
            "finish_reason": data["choices"][0].get("finish_reason") if data else None,
            "model": model,
            "temperature": args.temperature,
            "thinking": "disabled",
            "prompt_version": "h_v1",
            **usage_fields(data or {}),
        }
        if data:
            task_dir = out_root / "raw" / task_id
            task_dir.mkdir(parents=True, exist_ok=True)
            (task_dir / "response.json").write_text(
                json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            result["response_file"] = rel(task_dir / "response.json")

        results.append(result)
        result_map[task_id] = result
        write_jsonl(
            results_path,
            [result_map[tid] for tid in dataset_rows if tid in result_map],
        )

        if status in {"ok", "empty"}:
            hyp_map[task_id] = {
                "id": task_id,
                "function_name": row["function_name"],
                "prompt_version": "h_v1",
                "model": model,
                "hypotheses": hypotheses,
            }
        else:
            hyp_map.pop(task_id, None)
        write_jsonl(
            hypotheses_path,
            [hyp_map[tid] for tid in dataset_rows if tid in hyp_map],
        )
        time.sleep(args.sleep)

    # Preserve existing H entries for tasks that were not selected in a partial run.
    write_jsonl(
        hypotheses_path,
        [hyp_map[tid] for tid in dataset_rows if tid in hyp_map],
    )
    write_jsonl(
        results_path,
        [result_map[tid] for tid in dataset_rows if tid in result_map],
    )

    summary = summarize(results, args.top_k, model)
    summary["temperature"] = args.temperature
    summary["thinking"] = "disabled"
    summary["max_tokens"] = args.max_tokens
    summary["prompt_version"] = "h_v1"
    (out_root / "token_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    failures = [x for x in results if x.get("status") not in {"ok", "empty"}]
    write_jsonl(out_root / "failures.jsonl", failures)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print(f"hypotheses -> {hypotheses_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
