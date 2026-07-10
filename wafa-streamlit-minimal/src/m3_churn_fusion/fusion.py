"""Transparent fusion of behaviour score + text signal (not a model).

Every decision is line-by-line defensible: ``fuse`` returns a human-readable
trace, and the confirmed-leaver rule requires TEXT AND BEHAVIOUR so a noisy
text signal alone can never trigger the dignified-goodbye pathway.
"""
from __future__ import annotations

from typing import Any, Dict, List, Tuple

from ..config import (BASE_TEXT_WEIGHT, LOW_SIGNAL_CONF,
                      LOW_SIGNAL_CONF_TEXT_WEIGHT, RISK_TIER_HIGH,
                      RISK_TIER_MEDIUM, SIGNAL_MAP)


def _tier(fused: float) -> str:
    if fused >= RISK_TIER_HIGH:
        return "High"
    if fused >= RISK_TIER_MEDIUM:
        return "Medium"
    return "Low"


def fuse(behaviour_score: float, churn_signal: str,
         signal_confidence: float) -> Tuple[float, str, List[str]]:
    """fused = (1-w_t)·behaviour + w_t·SIGNAL_MAP[signal], traced.

    The text weight drops from BASE_TEXT_WEIGHT to LOW_SIGNAL_CONF_TEXT_WEIGHT
    when M2's signal confidence is below LOW_SIGNAL_CONF.
    """
    b = float(behaviour_score)
    conf = float(signal_confidence)
    low_conf = conf < LOW_SIGNAL_CONF
    w_t = LOW_SIGNAL_CONF_TEXT_WEIGHT if low_conf else BASE_TEXT_WEIGHT
    w_b = 1.0 - w_t
    prior = SIGNAL_MAP[churn_signal]
    fused = max(0.0, min(1.0, w_b * b + w_t * prior))
    tier = _tier(fused)

    trace = [
        (f"text_weight={w_t:.2f} "
         + (f"(signal_confidence {conf:.2f} < {LOW_SIGNAL_CONF:.2f} -> "
            f"downweighted from {BASE_TEXT_WEIGHT:.2f})" if low_conf
            else f"(signal_confidence {conf:.2f} >= {LOW_SIGNAL_CONF:.2f})")),
        (f"fused = {w_b:.2f}*behaviour({b:.3f}) + {w_t:.2f}*"
         f"signal_map[{churn_signal}]({prior:.2f}) = {fused:.4f}"),
        (f"risk_tier = {tier} (thresholds: >={RISK_TIER_HIGH:.2f} High, "
         f">={RISK_TIER_MEDIUM:.2f} Medium)"),
    ]
    return fused, tier, trace


def is_confirmed_leaver(explicit_departure: bool,
                        profile: Dict[str, Any]) -> bool:
    """Text AND behaviour: explicit departure + (salary stopped OR intl spike)."""
    return bool(explicit_departure) and (
        not bool(profile.get("salary_credit_active", True))
        or bool(profile.get("intl_transfer_spike", False)))


__all__ = ["fuse", "is_confirmed_leaver"]
