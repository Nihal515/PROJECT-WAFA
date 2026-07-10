"""M2 — Text Intelligence. Public entry point: run_m2(c1) -> C2.

Classifies issue_type + churn_signal from ``text_raw`` (NEVER from the display
gloss), extracts entities and the explicit-departure trigger with transparent
rules, and attaches guardrail flags for downstream weighting/review.
"""
from __future__ import annotations

from typing import Any, Dict, Optional

from .. import config
from ..contracts import KNOWN_LANGUAGES, validate_c1, validate_c2
from .backends import resolve_backend
from .departure import detect_code_switching, detect_explicit_departure
from .entities import extract_entities


def run_m2(c1: Dict[str, Any], backend: Optional[str] = None) -> Dict[str, Any]:
    """Turn an enriched message (C1) into text signals (C2). Pure function."""
    validate_c1(c1)
    text = c1["text_raw"]  # classify from the original text, never display_en

    model = resolve_backend(backend)
    issue_type, issue_conf, churn_signal, signal_conf = model.predict(text)

    entities = extract_entities(text)
    departure, matched = detect_explicit_departure(text)

    guard_flags = []
    if (c1.get("language") not in KNOWN_LANGUAGES
            or float(c1.get("lang_confidence", 1.0)) < config.LOW_LANG_CONF):
        guard_flags.append("unknown_language_from_m1")
    if issue_conf < config.LOW_ISSUE_CONF:
        guard_flags.append("low_issue_confidence")
    if signal_conf < config.LOW_SIGNAL_CONF:
        guard_flags.append("low_signal_confidence")
    if (issue_type in config.ISSUE_TYPES_EXPECTING_ENTITIES
            and not any(entities.values())):
        guard_flags.append("entity_extraction_empty")
    if detect_code_switching(text):
        guard_flags.append("possible_code_switching")
    if departure:
        guard_flags.append("explicit_departure_phrase")

    c2 = {
        "message_id": c1["message_id"],
        "customer_id": c1["customer_id"],
        "issue_type": issue_type,
        "issue_confidence": round(float(issue_conf), 4),
        "churn_signal": churn_signal,
        "signal_confidence": round(float(signal_conf), 4),
        "entities": entities,
        "explicit_departure": bool(departure),
        "model_version": f"m2-{model.name}-v1",
        "guard_flags": guard_flags,
    }
    return validate_c2(c2)


# Alias for the dashboard skeleton (implementation.md §8): m2.run(c1)
run = run_m2

__all__ = ["run_m2", "run"]
