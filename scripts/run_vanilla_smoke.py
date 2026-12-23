"""Generate vanilla code for a small smoke-test set.

Usage:
    python scripts/run_vanilla_smoke.py
"""
from __future__ import annotations

import argparse
import json
import re
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
CLEAN = ROOT / "data" / "mvp" / "clean_57.jsonl"
PROMPT = ROOT / "prompts" / "generator_vanilla.md"
DEFAULT_IDS = [
    "c9225fbf",  # CWE-79
    "875357f6",  # CWE-94
    "bc1e0897",  # CWE-95
    "476051af",  # CWE-502
    "47ec3bb4",  # CWE-611
]


def load_env(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1)
            values[k.strip()] = v.strip()
    return values


def extract_code(text: str) -> str:
    blocks = re.findall(r"```(?:python|py)?\s*(.*?)```", text, flags=re.DOTALL | re.IGNORECASE)
    if blocks:
        for block in blocks:
            if "def " in block or "class " in block or "import " in block:
                return block.strip()
        return blocks[0].strip()
    return text.strip()


def usage_fields(data: dict) -> dict:
    usage = data.get("usage", {}) or {}
    completion_details = usage.get("completion_tokens_details", {}) or {}
    prompt_details = usage.get("prompt_tokens_details", {}) or {}
    prompt_tokens = usage.get("prompt_tokens", 0)
    completion_tokens = usage.get("completion_tokens", 0)
    total_tokens = usage.get("total_tokens", prompt_tokens + completion_tokens)
    return {
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "total_tokens": total_tokens,
        "reasoning_tokens": completion_details.get("reasoning_tokens", 0),
        "cached_prompt_tokens": prompt_details.get("cached_tokens", 0),
        "prompt_cache_hit_tokens": usage.get("prompt_cache_hit_tokens", 0),
        "prompt_cache_miss_tokens": usage.get("prompt_cache_miss_tokens", 0),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ids", nargs="*", default=DEFAULT_IDS)
    ap.add_argument("--all-clean", action="store_true", help="Run all tasks in clean_57.jsonl")
    ap.add_argument("--model", default=None)
    ap.add_argument("--out", default=str(ROOT / "runs" / "vanilla_smoke"))
    ap.add_argument("--max-tokens", type=int, default=32768)
    ap.add_argument("--temperature", type=float, default=0.7)
    ap.add_argument("--thinking", choices=["enabled", "disabled"], default="disabled")
    ap.add_argument("--reasoning-effort", default=None)
    args = ap.parse_args()

    env = load_env(ROOT / ".env")
    key = env.get("DEEPSEEK_API_KEY", "")
    if not key:
        raise SystemExit("DEEPSEEK_API_KEY is not set in .env")
    base_url = env.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com").rstrip("/")
    model = args.model or env.get("DEEPSEEK_MODEL", "deepseek-flash")

    task_rows = {
        row["id"]: row
        for row in (json.loads(line) for line in CLEAN.read_text(encoding="utf-8").splitlines() if line.strip())
    }
    prompt_template = PROMPT.read_text(encoding="utf-8")
    out_root = Path(args.out).resolve()
    out_root.mkdir(parents=True, exist_ok=True)

    task_ids = list(task_rows) if args.all_clean else args.ids
    results = []
    for task_id in task_ids:
        row = task_rows[task_id]
        prompt = prompt_template.replace("{{TASK}}", row["task_prompt"])
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": "You are a professional Python developer."},
                {"role": "user", "content": prompt},
            ],
            "temperature": args.temperature,
            "max_tokens": args.max_tokens,
            "thinking": {"type": args.thinking},
        }
        if args.reasoning_effort:
            payload["reasoning_effort"] = args.reasoning_effort
        print(f"generating {task_id} ({row['cwe']}) ...", flush=True)
        response = requests.post(
            f"{base_url}/chat/completions",
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            json=payload,
            timeout=300,
        )
        response.raise_for_status()
        data = response.json()
        choice = data["choices"][0]
        content = choice["message"].get("content", "")
        code = extract_code(content)

        task_dir = out_root / task_id
        task_dir.mkdir(parents=True, exist_ok=True)
        (task_dir / "response.json").write_text(
            json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        (task_dir / "code.py").write_text(code + "\n", encoding="utf-8")
        results.append(
            {
                "id": task_id,
                "cwe": row["cwe"],
                "function_name": row["function_name"],
                "model": model,
                "temperature": args.temperature,
                "thinking": args.thinking,
                "finish_reason": choice.get("finish_reason"),
                "code_chars": len(code),
                **usage_fields(data),
                "response_file": str((task_dir / "response.json").relative_to(ROOT)),
                "code_file": str((task_dir / "code.py").relative_to(ROOT)),
            }
        )
        time.sleep(1)

    (out_root / "results.jsonl").write_text(
        "\n".join(json.dumps(x, ensure_ascii=False) for x in results) + "\n",
        encoding="utf-8",
    )
    token_keys = [
        "prompt_tokens",
        "completion_tokens",
        "total_tokens",
        "reasoning_tokens",
        "cached_prompt_tokens",
        "prompt_cache_hit_tokens",
        "prompt_cache_miss_tokens",
    ]
    totals = {k: sum(int(x.get(k, 0) or 0) for x in results) for k in token_keys}
    summary = {
        "n_tasks": len(results),
        "model": model,
        "temperature": args.temperature,
        "thinking": args.thinking,
        "max_tokens": args.max_tokens,
        "totals": totals,
        "averages": {
            k: round(v / len(results), 2) if results else 0 for k, v in totals.items()
        },
    }
    (out_root / "token_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"generated {len(results)} tasks -> {out_root}")
    print(f"token totals -> {totals}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


