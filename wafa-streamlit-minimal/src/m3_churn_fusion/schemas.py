"""M3 feature schema — the single source of truth for model input columns.

``nationality_region`` (plus ids and the target) is structurally excluded here,
so it can never leak into the churn model; it stays available in C3 for the
fairness audit only.
"""
from __future__ import annotations

from typing import List

from .. import config


def model_input_columns() -> List[str]:
    """Exact column order the churn model was fit on (and predicts with)."""
    return (list(config.NUMERIC_FEATURES)
            + list(config.BOOLEAN_FEATURES)
            + list(config.CATEGORICAL_FEATURES))


def excluded_columns() -> List[str]:
    return list(config.EXCLUDED_FROM_MODEL)


__all__ = ["model_input_columns", "excluded_columns"]
