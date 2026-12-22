"""Generator interface."""
from __future__ import annotations

from .schemas import Hypothesis


def generate(task: str, hypotheses: list[Hypothesis] | None = None, cfg: dict | None = None) -> str:
    """Generate code for a task, optionally with hypotheses injected."""
    raise NotImplementedError("Generator not implemented yet.")
