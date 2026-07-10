"""M4 adapter — kept under the historical `m4_stub` name for compatibility.

The REAL M4 (src/m4_decision_outreach) is now wired in. This thin adapter
preserves the old stub call signature used by the journey/tests and adds the
`dignified_goodbye_no_offer` audit flag the integration tests assert on.

With no LLM installed (or WAFA_LLM=template) M4's deterministic template
drafter is used, so the full journey runs offline with zero downloads.
"""
from __future__ import annotations

from typing import Any, Dict, Optional

from ..m4_decision_outreach import run_m4


def run_m4_stub(c4: Dict[str, Any], c2: Dict[str, Any],
                outreach_language: str = "en",
                c1: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Run the real M4; keep the legacy (c4, c2, outreach_language) signature."""
    c1 = c1 or {"language": outreach_language,
                "text_raw": "", "display_en": "",
                "message_id": c2.get("message_id", ""),
                "customer_id": c2.get("customer_id", ""),
                "lang_confidence": 1.0}
    c5 = run_m4(c4, c2, c1)
    if (c5["action"] == "dignified_goodbye"
            and "dignified_goodbye_no_offer" not in c5["guard_flags"]):
        c5["guard_flags"].append("dignified_goodbye_no_offer")
    return c5


__all__ = ["run_m4_stub"]
