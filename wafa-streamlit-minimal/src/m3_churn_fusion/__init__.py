"""M3 — Churn Model & Fusion (Capability 2: UNDERSTAND).

Public API:
    run_m3(c2, profile) -> C4     # canonical name (workflow.md DoD)
    run(c2, profile)    -> C4     # alias for the dashboard skeleton
"""
from .fusion import fuse, is_confirmed_leaver
from .pipeline import run, run_m3
from .schemas import model_input_columns

__all__ = ["run_m3", "run", "fuse", "is_confirmed_leaver",
           "model_input_columns"]
