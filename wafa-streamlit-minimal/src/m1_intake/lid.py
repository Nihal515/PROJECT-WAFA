"""Language identification: Arabic-script rule + fastText (optional) + lexicon rescue.

Mirrors the algorithm in implementation.md section 4:
  * Arabic is caught by a Unicode-script rule -- more reliable than any model.
  * fastText lid.176 classifies the rest WHEN it is installed (see fasttext_model.py).
  * romanized Hindi/Tagalog are fastText's weak spot, so a cue-word lexicon rescues them.

If fastText is not installed (no 131 MB download), the script rule + lexicon detector runs
fully offline -- exactly the design's rescue path, elevated to be the always-available
primary. This is what lets M1 run everywhere during stitching without any model download.

Confidence semantics (contract C1): lang_confidence < 0.80 tells the dashboard to ask the
agent to confirm. Romanized rescues return 0.75/0.6 precisely so the agent is prompted.
"""
import re

from .lexicons import AR_RE, HI_HINTS, TL_HINTS

LANGS = ("en", "ar", "hi", "tl")
_TOKEN = re.compile(r"[a-z']+")


def _fasttext_predict(text: str):
    """Return (code, prob) from fastText lid.176 if available, else None."""
    try:
        from .fasttext_model import predict
        return predict(text)
    except Exception:
        return None


def _cue_counts(text: str):
    toks = set(_TOKEN.findall((text or "").lower()))
    return len(toks & HI_HINTS), len(toks & TL_HINTS)


def detect_language(text: str, forced: str = None):
    """Return ``(language, confidence)`` with ``language`` in LANGS.

    ``forced`` (the dashboard's manual override / agent-selected language) short-circuits
    everything and returns full confidence -- the human is authoritative.
    """
    if forced in LANGS:
        return forced, 1.0

    t = text or ""
    # 1. Arabic script beats any model.
    if AR_RE.search(t):
        return "ar", 0.99

    hi, tl = _cue_counts(t)
    ft = _fasttext_predict(t)

    # 2. fastText path (when installed) -- follows implementation.md section 4 exactly.
    if ft is not None:
        code, prob = ft
        if code not in ("en", "tl", "hi") or prob < 0.6:
            if hi >= 2 and hi >= tl:
                return "hi", 0.75
            if tl >= 2 and tl > hi:
                return "tl", 0.75
        if code in ("en", "hi", "tl"):
            return code, float(prob)
        return "en", 0.50  # low confidence -> dashboard asks the agent

    # 3. Offline fallback -- script rule already handled ar; use cue words for hi/tl/en.
    if hi >= 2 and hi >= tl:
        return "hi", 0.75
    if tl >= 2 and tl > hi:
        return "tl", 0.75
    if hi == 1 and hi > tl:
        return "hi", 0.60
    if tl == 1 and tl > hi:
        return "tl", 0.60
    return "en", (0.90 if hi == 0 and tl == 0 else 0.55)
