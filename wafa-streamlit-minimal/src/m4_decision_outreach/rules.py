"""The retention decision layer: a transparent, ordered rules table (first match wins).

This is deliberately NOT a model. The brief's deepest pattern -- "transparent rules where
money and trust are decided" -- makes this a hard requirement: every decision must be a
single readable line you can defend in front of a bank's board, and the fired rule is
carried verbatim into C5.rule_trace and onto the dashboard for auditability.

Ordering matters. R1 (the dignified goodbye) is unconditional and first: a confirmed
leaver is NEVER routed into a retention offer, no matter how valuable they are.
"""
from .economics import capped_offer
from ._compat import ACTIONS

# Per-action hard caps (AED). The 2%-of-CLV cap in economics.py is applied on top; the
# smaller of the two always wins.
FEE_WAIVER_HARD_CAP = 500
RATE_OFFER_HARD_CAP = 1000


def decide(c4: dict, c2: dict):
    """Choose a retention action from the fused risk (C4) and the text signals (C2).

    Returns ``(action, offer_budget_aed, rule_trace)`` where ``action`` is one of
    contracts.ACTIONS, ``offer_budget_aed`` is a float (0 for non-monetary actions), and
    ``rule_trace`` is a list of human-readable fired-rule strings.
    """
    trace = []
    tier = c4["risk_tier"]
    issue = c2["issue_type"]
    seg = c4.get("segment", "Mass")
    clv = c4.get("clv_estimate_aed", 0) or 0

    # R1 -- Confirmed leaver: dignified goodbye, always first, no retention offer.
    if c4.get("confirmed_leaver"):
        trace.append(
            "R1: confirmed_leaver == true -> dignified_goodbye (leaving-well pathway, no retention offer)")
        return "dignified_goodbye", 0, trace

    # R2 -- High risk + a fee complaint: waive the fee that is driving them away.
    if tier == "High" and issue == "Fees_Charges":
        budget = capped_offer(clv, FEE_WAIVER_HARD_CAP)
        trace.append(
            f"R2: tier High and issue Fees_Charges -> fee_waiver "
            f"(budget {budget} AED = min(2% CLV, {FEE_WAIVER_HARD_CAP}))")
        return "fee_waiver", budget, trace

    # R3 -- High risk + high-value segment: a human relationship manager, not a cash offer.
    if tier == "High" and seg in ("Premium", "Private"):
        trace.append(
            f"R3: tier High and segment {seg} -> rm_call (relationship-manager outreach, no cash offer)")
        return "rm_call", 0, trace

    # R4 -- High risk + a product/pricing issue: a genuine rate offer.
    if tier == "High" and issue in ("Loan_Mortgage", "Remittance_Transfer"):
        budget = capped_offer(clv, RATE_OFFER_HARD_CAP)
        trace.append(
            f"R4: tier High and issue {issue} -> rate_offer "
            f"(budget {budget} AED = min(2% CLV, {RATE_OFFER_HARD_CAP}))")
        return "rate_offer", budget, trace

    # R5 -- Technical friction (high OR medium): a priority service fix, no cash.
    if issue == "App_Technical" and tier in ("High", "Medium"):
        trace.append(
            f"R5: issue App_Technical and tier {tier} -> service_fix (priority technical resolution)")
        return "service_fix", 0, trace

    # R6 -- Medium risk otherwise: a proactive check-in call.
    if tier == "Medium":
        trace.append("R6: tier Medium -> rm_call (proactive check-in call)")
        return "rm_call", 0, trace

    # R7 -- Low risk: standard courteous service, no retention pressure.
    trace.append("R7: tier Low -> standard_service (courteous standard reply, no retention pressure)")
    return "standard_service", 0, trace


# Sanity: every action this table can emit is a valid contract enum. Fails fast at import
# time if someone edits an action string without updating contracts.ACTIONS.
_EMITTABLE = {"dignified_goodbye", "fee_waiver", "rm_call", "rate_offer",
              "service_fix", "standard_service"}
assert _EMITTABLE <= set(ACTIONS), "rules.py emits an action not in contracts.ACTIONS"
