"""
Frozen interface contracts for Project Wafa (M1 -> M2 -> M3 -> M4).

These contracts are the integration boundary between modules owned by
different teammates. They are intentionally plain ``dict`` schemas (not
classes) so any module in any style can produce/consume them.

STABILITY RULES (do not break these):
  * Do NOT rename keys after creation.
  * Do NOT remove keys.
  * Additive OPTIONAL keys are allowed only if documented here.
  * Validation functions fail LOUDLY (raise ``ContractError``) when required
    keys are missing or a controlled-vocabulary value is invalid.

Contracts
---------
  C1 : Enriched message   (M1 -> M2)
  C2 : Text signals       (M2 -> M3)
  C3 : Customer profile   (data -> M3)
  C4 : Risk assessment    (M3 -> M4)
  C5 : Outreach decision   (M4, stubbed here for full-journey testing)
"""
from __future__ import annotations

from typing import Any, Dict, List


# ---------------------------------------------------------------------------
# Controlled vocabularies (single source of truth for the whole project)
# ---------------------------------------------------------------------------
ISSUE_LABELS: List[str] = [
    "Account_Closure",
    "Remittance_Transfer",
    "Loan_Mortgage",
    "Fees_Charges",
    "Card_Services",
    "App_Technical",
    "General_Query",
]

CHURN_SIGNAL_LABELS: List[str] = ["High", "Medium", "Low"]

RISK_TIERS: List[str] = ["High", "Medium", "Low"]

# Languages M1 may emit (ISO-639-1-ish codes used in the dataset).
KNOWN_LANGUAGES: List[str] = ["en", "ar", "hi", "tl"]


class ContractError(ValueError):
    """Raised when a payload violates a frozen contract."""


# ---------------------------------------------------------------------------
# Internal validation helpers
# ---------------------------------------------------------------------------
def _require_keys(payload: Dict[str, Any], keys: List[str], contract: str) -> None:
    if not isinstance(payload, dict):
        raise ContractError(f"{contract}: expected dict, got {type(payload).__name__}")
    missing = [k for k in keys if k not in payload]
    if missing:
        raise ContractError(f"{contract}: missing required keys {missing}")


def _check_type(payload: Dict[str, Any], key: str, types: tuple, contract: str) -> None:
    val = payload[key]
    # bool is a subclass of int; guard so a bool never satisfies an int/float field.
    if bool in types and isinstance(val, bool):
        return
    if bool not in types and isinstance(val, bool) and (int in types or float in types):
        raise ContractError(f"{contract}: key '{key}' must be {types}, got bool")
    if not isinstance(val, types):
        raise ContractError(
            f"{contract}: key '{key}' must be {tuple(t.__name__ for t in types)}, "
            f"got {type(val).__name__}"
        )


def _check_in(payload: Dict[str, Any], key: str, allowed: List[str], contract: str) -> None:
    if payload[key] not in allowed:
        raise ContractError(
            f"{contract}: key '{key}'={payload[key]!r} not in allowed {allowed}"
        )


# ---------------------------------------------------------------------------
# C1 — Enriched Message from M1 into M2
# ---------------------------------------------------------------------------
C1_REQUIRED = ["message_id", "customer_id", "text_raw", "language", "lang_confidence", "display_en"]


def validate_c1(c1: Dict[str, Any]) -> Dict[str, Any]:
    """Validate an enriched message (M1 output / M2 input).

    Notes:
      * ``display_en`` is display-only. M2 classifies from ``text_raw``.
    """
    _require_keys(c1, C1_REQUIRED, "C1")
    _check_type(c1, "message_id", (str,), "C1")
    _check_type(c1, "customer_id", (str,), "C1")
    _check_type(c1, "text_raw", (str,), "C1")
    _check_type(c1, "language", (str,), "C1")
    _check_type(c1, "lang_confidence", (int, float), "C1")
    _check_type(c1, "display_en", (str,), "C1")
    if not 0.0 <= float(c1["lang_confidence"]) <= 1.0:
        raise ContractError("C1: lang_confidence must be in [0, 1]")
    return c1


# ---------------------------------------------------------------------------
# C2 — Text Signals from M2
# ---------------------------------------------------------------------------
C2_REQUIRED = [
    "message_id", "customer_id", "issue_type", "issue_confidence",
    "churn_signal", "signal_confidence", "entities", "explicit_departure",
    "model_version", "guard_flags",
]
C2_ENTITY_KEYS = ["amounts_aed", "products", "destinations", "dates"]


def validate_c2(c2: Dict[str, Any]) -> Dict[str, Any]:
    """Validate M2 output (text signals)."""
    _require_keys(c2, C2_REQUIRED, "C2")
    _check_type(c2, "message_id", (str,), "C2")
    _check_type(c2, "customer_id", (str,), "C2")
    _check_type(c2, "issue_type", (str,), "C2")
    _check_type(c2, "issue_confidence", (int, float), "C2")
    _check_type(c2, "churn_signal", (str,), "C2")
    _check_type(c2, "signal_confidence", (int, float), "C2")
    _check_type(c2, "entities", (dict,), "C2")
    _check_type(c2, "explicit_departure", (bool,), "C2")
    _check_type(c2, "model_version", (str,), "C2")
    _check_type(c2, "guard_flags", (list,), "C2")

    _check_in(c2, "issue_type", ISSUE_LABELS, "C2")
    _check_in(c2, "churn_signal", CHURN_SIGNAL_LABELS, "C2")
    for k in ("issue_confidence", "signal_confidence"):
        if not 0.0 <= float(c2[k]) <= 1.0:
            raise ContractError(f"C2: {k} must be in [0, 1]")

    missing_ent = [k for k in C2_ENTITY_KEYS if k not in c2["entities"]]
    if missing_ent:
        raise ContractError(f"C2.entities: missing keys {missing_ent}")
    for k in C2_ENTITY_KEYS:
        if not isinstance(c2["entities"][k], list):
            raise ContractError(f"C2.entities['{k}'] must be a list")
    return c2


# ---------------------------------------------------------------------------
# C3 — Customer Profile into M3
# ---------------------------------------------------------------------------
C3_REQUIRED = [
    "customer_id", "tenure_months", "segment", "products_held", "avg_balance_aed",
    "balance_trend_3m", "salary_credit_active", "remittance_count_3m",
    "intl_transfer_spike", "complaints_6m", "branch_visits_trend",
    "clv_estimate_aed", "nationality_region",
]


def validate_c3(c3: Dict[str, Any]) -> Dict[str, Any]:
    """Validate a customer profile (M3 input).

    ``nationality_region`` is present for FAIRNESS AUDITING ONLY and must never
    be used as a churn-model feature (enforced in ``m3_churn_fusion``).
    """
    _require_keys(c3, C3_REQUIRED, "C3")
    _check_type(c3, "customer_id", (str,), "C3")
    _check_type(c3, "tenure_months", (int,), "C3")
    _check_type(c3, "segment", (str,), "C3")
    _check_type(c3, "products_held", (int,), "C3")
    _check_type(c3, "avg_balance_aed", (int, float), "C3")
    _check_type(c3, "balance_trend_3m", (int, float), "C3")
    _check_type(c3, "salary_credit_active", (bool,), "C3")
    _check_type(c3, "remittance_count_3m", (int,), "C3")
    _check_type(c3, "intl_transfer_spike", (bool,), "C3")
    _check_type(c3, "complaints_6m", (int,), "C3")
    _check_type(c3, "branch_visits_trend", (int, float), "C3")
    _check_type(c3, "clv_estimate_aed", (int, float), "C3")
    _check_type(c3, "nationality_region", (str,), "C3")
    return c3


# ---------------------------------------------------------------------------
# C4 — Risk Assessment from M3
# ---------------------------------------------------------------------------
C4_REQUIRED = [
    "customer_id", "message_id", "behaviour_score", "text_signal", "fused_risk",
    "risk_tier", "confirmed_leaver", "drivers", "segment", "clv_estimate_aed",
    "fusion_trace", "model_version", "guard_flags",
]


def validate_c4(c4: Dict[str, Any]) -> Dict[str, Any]:
    """Validate M3 output (risk assessment)."""
    _require_keys(c4, C4_REQUIRED, "C4")
    _check_type(c4, "customer_id", (str,), "C4")
    _check_type(c4, "message_id", (str,), "C4")
    _check_type(c4, "behaviour_score", (int, float), "C4")
    _check_type(c4, "text_signal", (str,), "C4")
    _check_type(c4, "fused_risk", (int, float), "C4")
    _check_type(c4, "risk_tier", (str,), "C4")
    _check_type(c4, "confirmed_leaver", (bool,), "C4")
    _check_type(c4, "drivers", (list,), "C4")
    _check_type(c4, "segment", (str,), "C4")
    _check_type(c4, "clv_estimate_aed", (int, float), "C4")
    _check_type(c4, "fusion_trace", (list,), "C4")
    _check_type(c4, "model_version", (str,), "C4")
    _check_type(c4, "guard_flags", (list,), "C4")

    _check_in(c4, "risk_tier", RISK_TIERS, "C4")
    _check_in(c4, "text_signal", CHURN_SIGNAL_LABELS, "C4")
    for k in ("behaviour_score", "fused_risk"):
        if not 0.0 <= float(c4[k]) <= 1.0:
            raise ContractError(f"C4: {k} must be in [0, 1], got {c4[k]}")
    return c4


# ---------------------------------------------------------------------------
# C5 — Outreach Decision from M4 (stub-owned, validated for journey tests)
# ---------------------------------------------------------------------------
C5_REQUIRED = [
    "customer_id", "message_id", "action", "rule_trace", "offer_budget_aed",
    "outreach_language", "draft_text", "guard_flags", "llm_meta",
]


def validate_c5(c5: Dict[str, Any]) -> Dict[str, Any]:
    """Validate M4 outreach decision (stub output)."""
    _require_keys(c5, C5_REQUIRED, "C5")
    _check_type(c5, "customer_id", (str,), "C5")
    _check_type(c5, "message_id", (str,), "C5")
    _check_type(c5, "action", (str,), "C5")
    _check_type(c5, "rule_trace", (list,), "C5")
    _check_type(c5, "offer_budget_aed", (int, float), "C5")
    _check_type(c5, "outreach_language", (str,), "C5")
    _check_type(c5, "draft_text", (str,), "C5")
    _check_type(c5, "guard_flags", (list,), "C5")
    _check_type(c5, "llm_meta", (dict,), "C5")
    if float(c5["offer_budget_aed"]) < 0:
        raise ContractError("C5: offer_budget_aed must be >= 0")
    _check_in(c5, "action", list(ACTION_LABELS), "C5")
    if c5["action"] == "dignified_goodbye" and float(c5["offer_budget_aed"]) != 0:
        raise ContractError(
            "C5: dignified_goodbye pathway must carry NO retention offer "
            f"(offer_budget_aed={c5['offer_budget_aed']!r})")
    return c5


# ---------------------------------------------------------------------------
# C6 — Review Record from M5 (audit log, append-only)
# ---------------------------------------------------------------------------
C6_REQUIRED = [
    "message_id", "action", "reviewer_decision", "final_text",
    "override_action", "reviewer", "timestamp",
]


def validate_c6(c6: Dict[str, Any]) -> Dict[str, Any]:
    """Validate an M5 review record (audit-log row)."""
    _require_keys(c6, C6_REQUIRED, "C6")
    _check_type(c6, "message_id", (str,), "C6")
    _check_type(c6, "action", (str,), "C6")
    _check_type(c6, "reviewer_decision", (str,), "C6")
    _check_type(c6, "final_text", (str,), "C6")
    _check_type(c6, "reviewer", (str,), "C6")
    _check_type(c6, "timestamp", (str,), "C6")
    _check_in(c6, "reviewer_decision", list(DECISION_LABELS), "C6")
    return c6


# ---------------------------------------------------------------------------
# Controlled vocabularies for M4/M5 + tuple aliases used by the M1/M4 modules
# (implementation.md §2 spelling). Additive only — the lists above remain the
# canonical spine for M2/M3/framework code.
# ---------------------------------------------------------------------------
ACTION_LABELS: List[str] = [
    "fee_waiver", "rate_offer", "rm_call", "service_fix",
    "dignified_goodbye", "standard_service",
]
DECISION_LABELS: List[str] = ["approved", "edited", "rejected", "overridden"]

LANGS = tuple(KNOWN_LANGUAGES)
ISSUES = tuple(ISSUE_LABELS)
SIGNALS = tuple(CHURN_SIGNAL_LABELS)
TIERS = tuple(RISK_TIERS)
ACTIONS = tuple(ACTION_LABELS)
DECISIONS = tuple(DECISION_LABELS)


__all__ = [
    "ISSUE_LABELS", "CHURN_SIGNAL_LABELS", "RISK_TIERS", "KNOWN_LANGUAGES",
    "ACTION_LABELS", "DECISION_LABELS",
    "LANGS", "ISSUES", "SIGNALS", "TIERS", "ACTIONS", "DECISIONS",
    "ContractError",
    "validate_c1", "validate_c2", "validate_c3", "validate_c4", "validate_c5",
    "validate_c6",
    "C1_REQUIRED", "C2_REQUIRED", "C3_REQUIRED", "C4_REQUIRED", "C5_REQUIRED",
    "C6_REQUIRED",
]
