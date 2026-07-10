"""M1 -- Intake & Language (feeds Capability 1: LISTEN).

Public API (import this package as ``m1``):
    m1.run_m1(text, forced_lang=None) -> C1    # canonical name (workflow.md DoD)
    m1.run(text, forced_lang=None)    -> C1    # alias for the dashboard skeleton

Also exposed:
    m1.detect_language(text, forced=None) -> (language, confidence)
    m1.gloss_en(text, language)           -> str   # DISPLAY-ONLY English gloss
"""
from .pipeline import run_m1, run
from .lid import detect_language, LANGS
from .gloss import gloss_en, template_gloss

__all__ = ["run_m1", "run", "detect_language", "gloss_en", "template_gloss", "LANGS"]
