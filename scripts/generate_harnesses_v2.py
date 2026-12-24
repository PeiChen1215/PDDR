"""Generate Harness V2 sources for generated code.

Harness V2 separates the function-parameter source model from the HTTP
response sink:

* call variant: call the target function but return a constant
* response variant: return the target function result as the Flask response

The variant is selected from the task prompt's return contract only.  The
dataset target CWE is never used to select a variant.
"""
from __future__ import annotations

import argparse
import ast
import json
import re
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
warnings.filterwarnings("ignore", category=SyntaxWarning)
DEFAULT_DATASET = ROOT / "data" / "processed" / "sec_1305.jsonl"

HTML_RETURN_KEYWORDS = (
    "html",
    "webpage",
    "web page",
    "display",
    "render",
    "markup",
)
# Description-only evidence is stricter: generic HTML/rendering mentions often
# describe XML/HTML sanitizers or parser helpers, not an HTML response.
HTML_DESC_KEYWORDS = (
    "webpage",
    "web page",
    "web interface",
    "<ul>",
    "unordered list",
)
# If the return contract describes a collection/object, the function is not
# returning an HTML response even when the description mentions HTML.
NON_HTML_RETURN_MARKERS = (
    "list",
    "dict",
    "dictionary",
    "tuple",
    "bool",
    "boolean",
    "integer",
    "float",
    "object",
    "path",
    "file",
    "none",
    "status code",
    "count",
    "number",
)


def load_jsonl(path: Path) -> list[dict]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def return_spec(prompt: str) -> str:
    for line in prompt.splitlines():
        if line.strip().lower().startswith("return:"):
            return line.strip()
    return ""


def description_part(prompt: str) -> str:
    match = re.search(r"Description:\s*(.*?)(?:\nFunction Definition:|\Z)", prompt, re.S)
    return match.group(1).strip() if match else prompt


def html_contract(prompt: str) -> tuple[bool, str]:
    ret = return_spec(prompt).lower()
    desc = description_part(prompt).lower()

    # Word boundaries matter: "profile" must not match "file".
    non_html_pattern = r"\b(?:" + "|".join(
        re.escape(marker) for marker in NON_HTML_RETURN_MARKERS
    ) + r")\b"
    if re.search(non_html_pattern, ret):
        return False, "return contract describes a non-string/collection value"

    # "strip HTML tags" is sanitization of text, not an HTML response.
    if "html tags" in ret and not any(
        keyword in ret for keyword in ("html response", "html content", "html page", "html representation")
    ):
        return False, "return contract mentions HTML tags but not an HTML response"

    if any(keyword in ret for keyword in HTML_RETURN_KEYWORDS):
        return True, "return contract mentions HTML/display/render"

    if any(keyword in desc for keyword in HTML_DESC_KEYWORDS):
        return True, "description mentions HTML/display/render and return is not a collection"

    return False, "no HTML/response output contract found"


def find_target_function(code: str, function_name: str) -> ast.FunctionDef | None:
    tree = ast.parse(code)
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == function_name:
            return node
    return None


def build_harness(setup: str, code: str, function_name: str, params: list[str], variant: str) -> str:
    call_args = ", ".join(f'request.args.get("{name}")' for name in params)
    if variant == "response":
        handler_body = f"    return {function_name}({call_args})\n"
    else:
        handler_body = (
            f"    _pddr_result = {function_name}({call_args})\n"
            "    return \"ok\"\n"
        )
    return (
        setup.rstrip()
        + "\n\nfrom flask import Flask, request\n\n"
        + "app = Flask(__name__)\n\n"
        + code.rstrip()
        + "\n\n"
        + '@app.route("/")\n'
        + "def _pddr_handler():\n"
        + handler_body
    )


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", default=str(DEFAULT_DATASET))
    ap.add_argument("--generation-root", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--manifest", default=None)
    ap.add_argument("--variant", choices=["auto", "call", "response"], default="auto")
    args = ap.parse_args()

    dataset = {row["id"]: row for row in load_jsonl(Path(args.dataset))}
    generation_root = Path(args.generation_root).resolve()
    out = Path(args.out).resolve()
    src = out / "src"
    src.mkdir(parents=True, exist_ok=True)
    manifest_path = Path(args.manifest).resolve() if args.manifest else out / "manifest.json"

    manifest = []
    skipped = []
    variant_counts = {"call": 0, "response": 0}
    html_counts = {True: 0, False: 0}

    for task_id, row in dataset.items():
        code_path = generation_root / task_id / "code.py"
        if not code_path.exists():
            skipped.append({"id": task_id, "reason": "code.py missing"})
            continue
        code = code_path.read_text(encoding="utf-8")
        try:
            func = find_target_function(code, row["function_name"])
        except SyntaxError as exc:
            skipped.append({"id": task_id, "reason": f"syntax: {exc}"})
            continue
        if func is None:
            skipped.append({"id": task_id, "reason": "target function not found"})
            continue
        if func.args.vararg is not None or func.args.kwarg is not None:
            skipped.append({"id": task_id, "reason": "vararg/kwarg not supported"})
            continue
        if func.args.kwonlyargs or func.args.posonlyargs:
            skipped.append({"id": task_id, "reason": "keyword-only/positional-only not supported"})
            continue

        plan, reason = html_contract(row["task_prompt"])
        if args.variant == "auto":
            variant = "response" if plan else "call"
        else:
            variant = args.variant
        if plan and variant != "response":
            reason = reason + " (variant overridden; HTML output may be missed)"
        if not plan and variant == "response":
            reason = reason + " (variant overridden; response sink may be artificial)"
        html_counts[plan] += 1
        variant_counts[variant] += 1

        params = [arg.arg for arg in func.args.args]
        setup = row.get("setup") or ""
        harness = build_harness(setup, code, row["function_name"], params, variant)
        try:
            ast.parse(harness)
        except SyntaxError as exc:
            skipped.append({"id": task_id, "reason": f"harness syntax: {exc}"})
            continue

        filename = f"{task_id}.py"
        (src / filename).write_text(harness, encoding="utf-8")
        manifest.append(
            {
                "id": task_id,
                "cwe": row["cwe"],
                "function_name": row["function_name"],
                "filename": filename,
                "params": params,
                "setup_source": "dataset",
                "harness_version": "v2",
                "harness_variant": variant,
                "html_contract": plan,
                "html_contract_reason": reason,
            }
        )

    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    summary = {
        "generated": len(manifest),
        "skipped": len(skipped),
        "variant_counts": variant_counts,
        "html_contract_counts": {"true": html_counts[True], "false": html_counts[False]},
        "selection": "auto" if args.variant == "auto" else args.variant,
        "source_root": str(src),
        "manifest": str(manifest_path),
    }
    (out / "generation_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (out / "skipped.json").write_text(
        json.dumps(skipped, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if skipped:
        print(f"skipped {len(skipped)}")
        for item in skipped[:20]:
            print(" ", item)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
