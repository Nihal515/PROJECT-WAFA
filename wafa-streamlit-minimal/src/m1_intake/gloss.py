"""English gloss for the agent view (contract C1.display_en) -- DISPLAY ONLY.

Three tiers, best-available wins:
  1. Dataset-grounded phrase map (offline, exact for any generate_wafa_data.py message).
  2. NLLB-200 translation (for arbitrary free text) when transformers is installed.
  3. Passthrough of the original text (last resort) so a gloss is never fatal.

Because the gloss never feeds a downstream model (the contract says so explicitly), a
missing or approximate gloss can never change a decision -- it only affects what the human
agent reads on screen.

Set ``WAFA_GLOSS=template`` (or ``off``) to force the offline phrase gloss and never touch
NLLB -- used by the tests and fixture generator so they never download a 2.5 GB model.
"""
import os
import re

from .lexicons import GLOSS_PHRASES

_SPLIT = re.compile(r"[.،]")  # sentence boundary: period or Arabic comma


def _end_punct(s: str) -> str:
    """Ensure a glossed sentence ends with terminal punctuation (tidy display)."""
    return s if s.endswith((".", "!", "?", "…")) else s + "."


def template_gloss(text: str):
    """Gloss known phrases via the dataset phrase map.

    Returns ``(gloss, fully_covered)``. Known phrases are translated; unknown phrases are
    kept verbatim. ``fully_covered`` is True only if every non-empty phrase was recognised.
    """
    parts = [p.strip() for p in _SPLIT.split(text or "") if p.strip()]
    if not parts:
        return "", False
    out, known = [], 0
    for p in parts:
        hit = GLOSS_PHRASES.get(p.lower())
        if hit is not None:
            out.append(_end_punct(hit))
            known += 1
        else:
            out.append(_end_punct(p))
    gloss = re.sub(r"\s+", " ", " ".join(out)).strip()
    return gloss, known == len(parts)


def _offline_forced() -> bool:
    return os.environ.get("WAFA_GLOSS", "").lower() in ("template", "off", "none")


def gloss_en(text: str, lang: str) -> str:
    """Best-available English gloss of ``text`` written in ``lang``."""
    if lang == "en":
        return text

    tmpl, fully = template_gloss(text)
    if fully:                       # exact, offline -> best for the provided dataset
        return tmpl
    if _offline_forced():           # never touch NLLB in offline/CI mode
        return tmpl if tmpl and tmpl != text else text

    try:                            # arbitrary free text -> NLLB when installed
        from .nllb import translate
        return translate(text, lang)
    except Exception:
        # NLLB unavailable: return the partial phrase gloss if it helped, else the original.
        return tmpl if tmpl and tmpl != text else text
