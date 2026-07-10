"""
M1 stub — Intake & Language (owned by a teammate).

Produces a C1 enriched message from raw text for testing M2/M3.

# Replace with real M1 at integration time.

The real M1 will do proper language ID + confidence + an English gloss. This
stub uses a cheap script heuristic for language and a fixed confidence, and
sets display_en = text_raw (no translation). That is fine because M2 classifies
from text_raw, never from display_en.
"""
from __future__ import annotations

import re
from typing import Any, Dict

from ..contracts import validate_c1

_ARABIC_RE = re.compile(r"[؀-ۿ]")
_ROMAN_HI = {"hoon", "raha", "rahe", "mahine", "wapas", "chhod", "karza", "hai", "kaise"}
_TAGALOG = {"aalis", "lilipat", "uuwi", "kami", "susunod", "buwan", "ako", "po", "salamat"}


def _guess_language(text: str) -> str:
    """Very rough language guess. The REAL M1 replaces this."""
    if _ARABIC_RE.search(text):
        return "ar"
    tokens = set(re.findall(r"[a-z]+", text.lower()))
    if tokens & _TAGALOG:
        return "tl"
    if tokens & _ROMAN_HI:
        return "hi"
    return "en"


def run_m1_stub(text: str, message_id: str = "demo",
                customer_id: str = "FB1000", language: str | None = None,
                lang_confidence: float = 0.95) -> Dict[str, Any]:
    """Build a contract-valid C1 from raw text.

    Args:
        text: raw customer message.
        language: override the guessed language (e.g. from the dataset).
        lang_confidence: stubbed confidence; real M1 provides a true score.
    """
    lang = language or _guess_language(text)
    c1 = {
        "message_id": str(message_id),
        "customer_id": str(customer_id),
        "text_raw": str(text),
        "language": str(lang),
        "lang_confidence": float(lang_confidence),
        "display_en": str(text),  # no translation in the stub
    }
    return validate_c1(c1)


__all__ = ["run_m1_stub"]
