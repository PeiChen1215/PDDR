"""Conditioned repair-feedback construction."""
from __future__ import annotations

from .schemas import Evidence, Hypothesis, RepairState


def build_feedback(state: RepairState, cfg: dict) -> str:
    """Build state-specific repair feedback (D first, minimal H fields only)."""
    raise NotImplementedError("Feedback builder not implemented yet.")
