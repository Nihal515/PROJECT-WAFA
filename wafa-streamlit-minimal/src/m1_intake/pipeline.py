"""M1 -- Intake & Language. The module's public entry point.

    run_m1(text, forced_lang=None) -> C1

Turns a raw customer message into an EnrichedMessage (C1): detected language + confidence,
plus a DISPLAY-ONLY English gloss for the agent. Pure function; the only heavy state is the
lazily-loaded NLLB model inside the gloss path, which callers can skip with gloss=False.
"""
from .lid import detect_language
from .gloss import gloss_en
from ._compat import validate_c1


def run_m1(text: str, forced_lang: str = None, message_id: str = None,
           customer_id: str = None, gloss: bool = True) -> dict:
    """Detect language and attach an English gloss, returning a validated C1 dict.

    Args:
        text: the raw customer message (any of en/ar/hi/tl).
        forced_lang: agent-selected language from the dashboard override; wins over detection.
        message_id / customer_id: identifiers to carry through. For a live pasted message
            with no selection yet, they default to "M_LIVE" / "UNKNOWN" -- the dashboard
            (M5) fills real ids once a customer is chosen.
        gloss: set False to skip the (optionally heavy) English gloss and show raw text.
    """
    language, confidence = detect_language(text, forced_lang)
    display_en = gloss_en(text, language) if gloss else text

    c1 = {
        "message_id": message_id or "M_LIVE",
        "customer_id": customer_id or "UNKNOWN",
        "text_raw": text,
        "language": language,
        "lang_confidence": round(float(confidence), 2),
        "display_en": display_en,
    }
    validate_c1(c1)
    return c1


# Alias so the dashboard skeleton's `m1.run(text, forced_lang)` (implementation.md section 8)
# works alongside the workflow.md DoD name `run_m1`.
run = run_m1
