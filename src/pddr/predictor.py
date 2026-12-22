"""Predictor interface (to be implemented after 20-task MVP data is ready)."""
from __future__ import annotations

from .schemas import Hypothesis


def predict(context: str, cfg: dict) -> list[Hypothesis]:
    """Return top-k structured vulnerability hypotheses for a task context."""
    raise NotImplementedError("Predictor not implemented yet.")
