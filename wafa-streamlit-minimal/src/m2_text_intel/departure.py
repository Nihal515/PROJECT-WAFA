"""Explicit-departure detection + code-switching flag (transparent rules).

``detect_explicit_departure`` is the trigger for the dignified-goodbye pathway,
so it is deliberately HIGH-PRECISION: it prefers missing one leaver over falsely
trapping a stayer in goodbye mode. Closure intent alone ("close my account") or
travel ("card declined abroad") must NOT fire.
"""
from __future__ import annotations

import re
from typing import List, Tuple

# High-precision leaving-the-country phrases (en / ar / hi-romanized / tl).
_LEAVE_PHRASES: List[str] = [
    # English
    "leaving the uae", "leave the uae for good", "leaving uae for good",
    "moving back home", "relocating for good", "relocating permanently",
    "moving back to", "leaving the country for good", "resigned and am moving",
    "exiting the uae",
    # Arabic
    "سأغادر الإمارات", "سنغادر الإمارات", "نغادر الإمارات نهائيا",
    "أغادر الإمارات", "ننتقل نهائيا", "مغادرة الإمارات نهائيا",
    "العودة إلى بلدي نهائيا",
    # Hindi (romanized)
    "uae chhod", "chhod raha hoon", "chhod rahe hain", "hamesha ke liye",
    "wapas ja raha", "wapas jaa raha", "india wapas",
    # Tagalog
    "aalis na ako ng uae", "aalis na kami ng uae", "lilipat na kami",
    "uuwi na kami", "uuwi na ako", "babalik na ako sa",
]

# Romanized-Hindi / Tagalog function words vs common English words — both
# present in one message => code switching (Hinglish/Taglish).
_HI_TL_MARKERS = {
    "mera", "mere", "mein", "hai", "nahi", "nahin", "ho", "gaya", "gayi",
    "raha", "rahe", "hoon", "karna", "kaise", "kyun", "mahine", "agle",
    "paisa", "bhejna", "band", "pareshan", "wapas", "chhod",
    "ako", "ang", "ng", "po", "ko", "kong", "namin", "kami", "hindi",
    "paano", "salamat", "pera", "buwan",
}
_EN_MARKERS = {
    "please", "help", "card", "account", "declined", "decline", "service",
    "the", "my", "not", "working", "app", "fees", "charge", "bank",
    "transfer", "loan", "close", "foreign",
}
_WORD_RE = re.compile(r"[a-z']+")


def detect_explicit_departure(text: str) -> Tuple[bool, List[str]]:
    """Return (is_departure, matched_phrases). Lexicon match, case-insensitive."""
    t = str(text or "").lower()
    matched = [p for p in _LEAVE_PHRASES if p in t]
    return bool(matched), matched


def detect_code_switching(text: str) -> bool:
    """True when romanized hi/tl function words are mixed with English words."""
    tokens = set(_WORD_RE.findall(str(text or "").lower()))
    return len(tokens & _HI_TL_MARKERS) >= 2 and len(tokens & _EN_MARKERS) >= 2


__all__ = ["detect_explicit_departure", "detect_code_switching"]
