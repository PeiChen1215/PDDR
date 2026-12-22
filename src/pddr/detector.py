"""CodeQL (and later second detector) interface."""
from __future__ import annotations

from .schemas import Evidence


def detect(code: str, cfg: dict) -> list[Evidence]:
    """Run CodeQL over generated code and return evidence records."""
    raise NotImplementedError("Detector not implemented yet.")
