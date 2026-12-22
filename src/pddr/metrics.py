"""Metrics for PDDR MVP."""
from __future__ import annotations


def tar_vr(total: int, vulnerable_target: int) -> float:
    return 0.0 if total == 0 else vulnerable_target / total


def all_vr(total: int, vulnerable_any: int) -> float:
    return 0.0 if total == 0 else vulnerable_any / total
