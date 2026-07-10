"""IO helpers: dataset loading + C3 profile construction with type coercion."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

from ..config import CUSTOMERS_CSV, MESSAGES_CSV


def load_messages(path: Path = MESSAGES_CSV):
    """Load messages.csv as a pandas DataFrame."""
    import pandas as pd

    return pd.read_csv(path, encoding="utf-8")


def load_customers(path: Path = CUSTOMERS_CSV):
    """Load customers.csv as a pandas DataFrame."""
    import pandas as pd

    return pd.read_csv(path, encoding="utf-8")


def _to_bool(v: Any) -> bool:
    if isinstance(v, bool):
        return v
    return str(v).strip().lower() in {"true", "1", "yes", "t"}


def customer_row_to_c3(row: Dict[str, Any]) -> Dict[str, Any]:
    """Coerce a raw customers.csv row (dict) into a typed C3 profile.

    CSV values arrive as strings/numpy scalars; we coerce to the exact Python
    types the C3 contract requires so downstream validation passes.
    """
    return {
        "customer_id": str(row["customer_id"]),
        "tenure_months": int(row["tenure_months"]),
        "segment": str(row["segment"]),
        "products_held": int(row["products_held"]),
        "avg_balance_aed": float(row["avg_balance_aed"]),
        "balance_trend_3m": float(row["balance_trend_3m"]),
        "salary_credit_active": _to_bool(row["salary_credit_active"]),
        "remittance_count_3m": int(row["remittance_count_3m"]),
        "intl_transfer_spike": _to_bool(row["intl_transfer_spike"]),
        "complaints_6m": int(row["complaints_6m"]),
        "branch_visits_trend": float(row["branch_visits_trend"]),
        "clv_estimate_aed": int(row["clv_estimate_aed"]),
        "nationality_region": str(row["nationality_region"]),
    }


def load_profiles_by_id(path: Path = CUSTOMERS_CSV) -> Dict[str, Dict[str, Any]]:
    """Return {customer_id: C3 profile} for O(1) lookup during journeys."""
    df = load_customers(path)
    out: Dict[str, Dict[str, Any]] = {}
    for rec in df.to_dict(orient="records"):
        c3 = customer_row_to_c3(rec)
        out[c3["customer_id"]] = c3
    return out


def read_json(path: Path) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path: Path, obj: Any) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")
