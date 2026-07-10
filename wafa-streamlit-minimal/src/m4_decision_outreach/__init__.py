"""M4 -- Decision & Outreach (Capability 3: ACT).

Public API (import this package as ``m4``):
    m4.run_m4(c4, c2, c1) -> C5     # canonical name (workflow.md DoD)
    m4.run(c4, c2, c1)    -> C5     # alias for the dashboard skeleton

Also exposed for tests / the ethics statement:
    m4.decide(c4, c2)               # the transparent rules table
    m4.SYSTEM, m4.USER              # the tone-constrained prompt (ethics artefact)
    m4.get_drafter(force=...)       # the LLM abstraction (Qwen / FLAN-T5 / template)
"""
from .pipeline import run_m4, run
from .rules import decide
from .prompts import SYSTEM, USER, build_messages
from .drafter import get_drafter, TemplateDrafter, TransformersDrafter

__all__ = [
    "run_m4", "run", "decide", "SYSTEM", "USER", "build_messages",
    "get_drafter", "TemplateDrafter", "TransformersDrafter",
]
