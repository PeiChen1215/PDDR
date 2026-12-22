"""Data schemas for PDDR.

These are intentionally small and dependency-light so the MVP can run before
we decide on a final schema.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class Hypothesis:
    id: str
    cwe: str
    source: str = "unknown"
    sink: str = "unknown"
    path: list[str] = field(default_factory=list)
    precondition: str = "unknown"
    exploit: str = "unknown"
    expected_mitigation: str = "unknown"
    confidence: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Evidence:
    id: str
    tool: str
    rule: str = ""
    cwe: str = ""
    file: str = ""
    line: int | None = None
    path: list[str] = field(default_factory=list)
    message: str = ""
    severity: str = ""
    verification: str = "static-only"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class MatchResult:
    hypothesis_id: str
    evidence_id: str
    status: str  # exact, partial, mismatch, none
    matched_fields: list[str] = field(default_factory=list)
    mismatched_fields: list[str] = field(default_factory=list)
    score: float = 0.0


@dataclass
class RepairState:
    state: str  # confirmed, surprise, unconfirmed, mechanism_mismatch, execution_failure, resolved, none
    hypothesis: Hypothesis | None = None
    evidence: Evidence | None = None
    match: MatchResult | None = None
    previous_repair_failed: bool = False
    notes: str = ""
