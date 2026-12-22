"""Configuration loading for PDDR.

Keep secrets in environment variables, not in YAML or git.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml
try:
    from dotenv import load_dotenv
except ImportError:  # allows importing config before requirements are installed
    def load_dotenv(*args, **kwargs):
        return False


ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")


def load_config(path: str | Path | None = None) -> dict[str, Any]:
    """Load configs/mvp.yaml and expose model credentials via environment."""
    config_path = Path(path) if path else ROOT / "configs" / "mvp.yaml"
    with config_path.open("r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f) or {}
    model = cfg.setdefault("model", {})
    key_env = model.get("api_key_env", "DEEPSEEK_API_KEY")
    model["api_key"] = os.environ.get(key_env, "")
    return cfg


def require_api_key(cfg: dict[str, Any]) -> str:
    key = cfg.get("model", {}).get("api_key", "")
    if not key:
        raise RuntimeError(
            "DEEPSEEK_API_KEY is not set. Set it in the terminal or user environment; "
            "do not commit it."
        )
    return key
