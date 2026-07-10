"""M4 -- Decision & Outreach. The module's public entry point.

    run_m4(c4, c2, c1) -> C5

Consumes C4 (RiskAssessment), C2 (TextSignals) and C1 (EnrichedMessage); returns a
validated C5 (ActionPacket). Pure function: no global state except the drafter singleton
(the loaded LLM), which callers may override by passing ``drafter=``.
"""
from .rules import decide
from .prompts import build_messages
from .drafter import get_drafter
from .guard import collect_allowed, hallucination_flags
from ._compat import validate_c5


def run_m4(c4: dict, c2: dict, c1: dict = None, drafter=None) -> dict:
    """Decide the retention action and draft the outreach, guarded and validated.

    ``c1`` is optional -- only ``language`` and ``text_raw`` are read from it, and both
    degrade gracefully (English / empty). This keeps M4 runnable from C4+C2 alone if the
    integrator has not wired M1 yet.
    """
    c1 = c1 or {}

    # 1. Transparent decision (readable rules, first match wins).
    action, offer_budget_aed, rule_trace = decide(c4, c2)

    # 2. Draft the outreach with the tone-constrained prompt.
    language = c1.get("language", "en")
    system, user = build_messages(action, language, c4, c2, c1, offer_budget_aed)
    d = drafter or get_drafter()
    draft_text, llm_meta, outreach_language, extra_flags = d.draft(
        action, language, (c2 or {}).get("entities", {}), offer_budget_aed, system, user, c1)

    # 3. Hallucination guard: every figure/date in the draft must trace to the facts.
    allowed_numbers, _facts_text, allowed_dates = collect_allowed(c4, c2, c1, offer_budget_aed)
    guard_flags, _details = hallucination_flags(draft_text, allowed_numbers, allowed_dates)
    guard_flags = list(dict.fromkeys(guard_flags + extra_flags))  # de-dupe, keep order

    # 4. Assemble and validate the C5 contract.
    c5 = {
        "customer_id": c4.get("customer_id") or (c2 or {}).get("customer_id"),
        "message_id": c4.get("message_id") or (c2 or {}).get("message_id"),
        "action": action,
        "rule_trace": rule_trace,
        "offer_budget_aed": offer_budget_aed,
        "outreach_language": outreach_language,
        "draft_text": draft_text,
        "guard_flags": guard_flags,
        "llm_meta": llm_meta,
    }
    validate_c5(c5)
    return c5


# Alias so the dashboard skeleton's `m4.run(c4, c2, c1)` (implementation.md section 8) works
# alongside the workflow.md DoD name `run_m4`.
run = run_m4
