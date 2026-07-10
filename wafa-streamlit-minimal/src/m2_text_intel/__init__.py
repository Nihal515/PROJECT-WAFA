"""M2 — Text Intelligence (Capability 1: LISTEN).

Public API:
    run_m2(c1) -> C2      # canonical name (workflow.md DoD)
    run(c1)    -> C2      # alias for the dashboard skeleton
"""
from .departure import detect_code_switching, detect_explicit_departure
from .entities import extract_entities
from .pipeline import run, run_m2

__all__ = [
    "run_m2", "run", "extract_entities",
    "detect_explicit_departure", "detect_code_switching",
]
