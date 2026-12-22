"""MVP runner skeleton.

After data and modules are implemented, this will run the 20-task MVP.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pddr.config import load_config  # noqa: E402
from pddr.pipeline import run_mvp  # noqa: E402


def main() -> int:
    cfg = load_config()
    print("PDDR MVP runner is a skeleton.")
    print("Model:", cfg.get("model", {}).get("model"))
    print("Task list:", cfg.get("data", {}).get("task_list"))
    print("Next: implement predictor/generator/detector and prepare 20 tasks.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
