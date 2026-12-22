"""Repair interface."""
from __future__ import annotations

from .schemas import Evidence, Hypothesis


def repair(code: str, feedback: str, cfg: dict) -> str:
    """Return repaired code using a direct, explained, or PDDR-style feedback string."""
    raise NotImplementedError("Repair not implemented yet.")
