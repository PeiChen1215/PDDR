"""H-D matching interface."""
from __future__ import annotations

from .schemas import Evidence, Hypothesis, MatchResult


def match(hypothesis: Hypothesis, evidence: Evidence) -> MatchResult:
    """Match one hypothesis and one detector evidence item."""
    raise NotImplementedError("Matcher not implemented yet.")
