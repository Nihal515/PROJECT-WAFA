"""Offer economics: never spend more retaining a customer than they are worth.

The brief's stretch requirement (Capability 3) and the Architecture Design Document both
cap every retention offer at 2% of the customer's estimated lifetime value (CLV). This
module is the single, testable place that cap is enforced, so the rules table stays
readable and the cap is auditable in isolation.
"""

TWO_PCT_OF_CLV = 0.02


def retention_cap_aed(clv_estimate_aed) -> float:
    """The maximum AED we may ever spend retaining this customer (2% of CLV)."""
    try:
        clv = float(clv_estimate_aed)
    except (TypeError, ValueError):
        clv = 0.0
    return max(0.0, round(TWO_PCT_OF_CLV * clv, 2))


def capped_offer(clv_estimate_aed, hard_cap_aed: float) -> float:
    """Offer budget for an action: the smaller of the 2%-CLV cap and a per-action hard cap.

    e.g. a fee waiver is capped at 500 AED regardless of CLV; a rate offer at 1000 AED.
    Whichever is lower wins, so a Mass-segment customer never receives a Private-sized offer.
    """
    return round(min(retention_cap_aed(clv_estimate_aed), float(hard_cap_aed)), 2)
