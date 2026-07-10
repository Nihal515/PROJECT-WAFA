"""Full journey — REAL modules stitched end-to-end: M1 -> M2 -> M3 -> M4.

Historically this file proved the stitch with stubs; the real M1 (intake &
language) and real M4 (decision & outreach) are now wired in, so it runs the
complete platform for one message and returns all four contract payloads.
Kept under the historical name so every existing import keeps working.

Runs fully offline: M1 falls back to its script-rule+lexicon detector and
template gloss when fastText/NLLB are absent, and M4 falls back to its
deterministic template drafter when no LLM is installed (or WAFA_LLM=template).

Run:  python -m src.integration_stubs.journey_stub
"""
from __future__ import annotations

import json
from typing import Any, Dict, Optional

from ..m1_intake import run_m1
from ..m2_text_intel.pipeline import run_m2
from ..m3_churn_fusion.pipeline import run_m3
from ..utils.io import load_profiles_by_id
from .m4_stub import run_m4_stub


def run_journey(text: str, customer_id: str, message_id: str = "demo",
                language: Optional[str] = None,
                profiles: Optional[Dict[str, Dict[str, Any]]] = None,
                backend: Optional[str] = None) -> Dict[str, Any]:
    """Full pipeline for one message. Returns {c1, c2, c4, c5}."""
    profiles = profiles or load_profiles_by_id()
    if customer_id not in profiles:
        raise KeyError(f"unknown customer_id {customer_id!r} (not in customers.csv)")

    c1 = run_m1(text, forced_lang=language, message_id=message_id,
                customer_id=customer_id)
    c2 = run_m2(c1, backend=backend)
    c4 = run_m3(c2, profiles[customer_id])
    c5 = run_m4_stub(c4, c2, outreach_language=c1["language"], c1=c1)
    return {"c1": c1, "c2": c2, "c4": c4, "c5": c5}


def _demo() -> None:
    profiles = load_profiles_by_id()
    out = run_journey(
        "how do I close my salary account. I have already resigned and am moving back home.",
        customer_id="FB1186", message_id="M0007", language="en", profiles=profiles)
    print(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    _demo()
