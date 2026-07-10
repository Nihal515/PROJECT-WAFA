"""Project Wafa — inference & analytics engine for the dashboard.

Every number rendered by the UI is produced here by the REAL project modules:

    M1  src.m1_intake.run_m1                (language ID + English gloss)
    M2  src.m2_text_intel.pipeline.run_m2   (issue + churn-signal + entities)
    M3  src.m3_churn_fusion.pipeline.run_m3 (behaviour LR + transparent fusion)
    M4  src.integration_stubs.m4_stub       (rules table + drafter + guard)

Model evaluation (confusion matrix, ROC, calibration, per-language parity,
fairness-by-region) is computed LIVE from the shipped artefacts and CSVs on a
held-out stratified split — the dashboard never displays hard-coded metrics.
"""
from __future__ import annotations

import os
import time
import warnings
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

# Force the deterministic template drafter on Streamlit Cloud (no torch),
# and silence the sklearn cross-version unpickle notice (versions are pinned
# in requirements.txt; locally a minor mismatch is harmless for LR pipelines).
os.environ.setdefault("WAFA_LLM", "template")
warnings.filterwarnings("ignore")

import joblib
import numpy as np
import pandas as pd
import streamlit as st

from sklearn.calibration import calibration_curve
from sklearn.metrics import (accuracy_score, confusion_matrix, f1_score,
                             precision_score, recall_score, roc_auc_score,
                             roc_curve)
from sklearn.model_selection import train_test_split

from src.config import (CUSTOMERS_CSV, MESSAGES_CSV, M2_MODELS_DIR,
                        M3_MODELS_DIR, RANDOM_SEED as SEED)
from src.contracts import ISSUE_LABELS
from src.m1_intake import run_m1
from src.m2_text_intel.pipeline import run_m2
from src.m3_churn_fusion.pipeline import run_m3
from src.m3_churn_fusion.schemas import model_input_columns
from src.integration_stubs.m4_stub import run_m4_stub

# Fusion thresholds (fall back to documented defaults if renamed upstream).
try:
    from src.config import RISK_TIER_HIGH as TIER_HIGH
except ImportError:  # pragma: no cover
    TIER_HIGH = 0.70
try:
    from src.config import RISK_TIER_MEDIUM as TIER_MEDIUM
except ImportError:  # pragma: no cover
    TIER_MEDIUM = 0.40

LANG_NAMES = {"en": "English", "ar": "Arabic", "hi": "Hindi", "tl": "Tagalog"}
ACTION_LABELS = {
    "dignified_goodbye": "Dignified Goodbye",
    "fee_waiver": "Fee Waiver",
    "rate_offer": "Rate Offer",
    "rm_call": "Relationship-Manager Call",
    "service_fix": "Priority Service Fix",
    "standard_service": "Standard Service",
}

# Retention-uplift assumptions used ONLY for the ROI transparency panel
# (labelled as assumptions in the UI, per the ethics requirement).
UPLIFT_BY_ACTION = {
    "fee_waiver": 0.30, "rate_offer": 0.28, "rm_call": 0.22,
    "service_fix": 0.18, "standard_service": 0.02, "dignified_goodbye": 0.0,
}
ACTION_COST = {
    "fee_waiver": 500, "rate_offer": 750, "rm_call": 120,
    "service_fix": 80, "standard_service": 0, "dignified_goodbye": 0,
}

# One-click professor demo scenarios (verified end-to-end against the real
# pipeline; each exercises a DIFFERENT branch of the decision engine).
DEMO_SCENARIOS = [
    {
        "key": "high_risk_ar",
        "icon": "🔴",
        "title": "High-Risk · Arabic",
        "desc": "Premium customer (CLV 247K AED) complains about fees in Arabic → R2 fee-waiver path.",
        "text": "الرسوم مرتفعة جدا على حسابي وأنا أفكر في ترك البنك",
        "customer_id": "FB1067",
        "language": None,
    },
    {
        "key": "uae_leaver",
        "icon": "✈️",
        "title": "Genuine UAE Leaver",
        "desc": "Confirmed relocation → R1 dignified-goodbye, offer budget forced to 0 AED.",
        "text": "I am leaving the UAE for good next month, please close my account and transfer everything to India.",
        "customer_id": "FB1102",
        "language": "en",
    },
    {
        "key": "hindi_card",
        "icon": "💳",
        "title": "High-Risk · Hindi",
        "desc": "Card declined abroad, frustrated tone in Hindi → R3 relationship-manager call.",
        "text": "mera card foreign mein decline ho gaya, bahut pareshan hoon service se",
        "customer_id": "FB1045",
        "language": None,
    },
    {
        "key": "routine",
        "icon": "🟢",
        "title": "Routine Low-Risk Query",
        "desc": "Simple service question, healthy customer → R7 standard service, zero retention pressure.",
        "text": "What are your branch working hours during Ramadan?",
        "customer_id": "FB1003",
        "language": "en",
    },
]


# ---------------------------------------------------------------------------
# Cached data / model loaders
# ---------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def load_customers() -> pd.DataFrame:
    return pd.read_csv(CUSTOMERS_CSV)


@st.cache_data(show_spinner=False)
def load_messages() -> pd.DataFrame:
    return pd.read_csv(MESSAGES_CSV)


@st.cache_data(show_spinner=False)
def profiles_by_id() -> Dict[str, Dict[str, Any]]:
    df = load_customers()
    return {r["customer_id"]: r.to_dict() for _, r in df.iterrows()}


@st.cache_resource(show_spinner=False)
def churn_model():
    return joblib.load(M3_MODELS_DIR / "churn_lr_calibrated.joblib")


@st.cache_resource(show_spinner=False)
def issue_model():
    return joblib.load(M2_MODELS_DIR / "issue_tfidf_lr.joblib")


@st.cache_resource(show_spinner=False)
def signal_model():
    return joblib.load(M2_MODELS_DIR / "signal_tfidf_lr.joblib")


# ---------------------------------------------------------------------------
# Timed end-to-end journey (the real M1→M2→M3→M4 spine, instrumented)
# ---------------------------------------------------------------------------
def run_timed_journey(text: str, customer_id: str,
                      language: Optional[str] = None,
                      outreach_language: Optional[str] = None) -> Dict[str, Any]:
    """Run the full pipeline for one message with per-stage latency capture.

    Mirrors ``src.integration_stubs.journey_stub.run_journey`` exactly, but
    times each contract hop so the Developer Console / AI-thinking animation
    can show genuine latencies instead of theatrics.
    """
    profiles = profiles_by_id()
    if customer_id not in profiles:
        raise KeyError(f"Unknown customer_id {customer_id!r}")

    timings: Dict[str, float] = {}
    t = time.perf_counter()
    c1 = run_m1(text, forced_lang=language, message_id=f"UI-{int(time.time())}",
                customer_id=customer_id)
    timings["M1 · Intake & Language"] = (time.perf_counter() - t) * 1000

    t = time.perf_counter()
    c2 = run_m2(c1)
    timings["M2 · Text Intelligence"] = (time.perf_counter() - t) * 1000

    t = time.perf_counter()
    c4 = run_m3(c2, profiles[customer_id])
    timings["M3 · Churn & Fusion"] = (time.perf_counter() - t) * 1000

    t = time.perf_counter()
    c5 = run_m4_stub(c4, c2,
                     outreach_language=outreach_language or c1["language"],
                     c1=c1)
    timings["M4 · Decision & Outreach"] = (time.perf_counter() - t) * 1000

    return {
        "c1": c1, "c2": c2, "c4": c4, "c5": c5,
        "timings_ms": timings,
        "total_ms": sum(timings.values()),
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "profile": profiles[customer_id],
    }


def issue_probabilities(text: str) -> pd.DataFrame:
    """Full class-probability distribution for the classification tab."""
    model = issue_model()
    proba = model.predict_proba([text])[0]
    return (pd.DataFrame({"issue": model.classes_, "probability": proba})
            .sort_values("probability", ascending=False)
            .reset_index(drop=True))


def signal_probabilities(text: str) -> pd.DataFrame:
    model = signal_model()
    proba = model.predict_proba([text])[0]
    return (pd.DataFrame({"signal": model.classes_, "probability": proba})
            .sort_values("probability", ascending=False)
            .reset_index(drop=True))


# ---------------------------------------------------------------------------
# Portfolio-wide behaviour scoring (drives Analytics + Risk Center)
# ---------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def scored_customers() -> pd.DataFrame:
    df = load_customers().copy()
    df["behaviour_score"] = churn_model().predict_proba(
        df[model_input_columns()])[:, 1]
    df["risk_tier"] = np.select(
        [df["behaviour_score"] >= TIER_HIGH, df["behaviour_score"] >= TIER_MEDIUM],
        ["High", "Medium"], default="Low")
    df["clv_at_risk"] = df["behaviour_score"] * df["clv_estimate_aed"]
    return df


@st.cache_data(show_spinner=False)
def portfolio_kpis() -> Dict[str, Any]:
    cust = scored_customers()
    msgs = load_messages()
    high = cust[cust["risk_tier"] == "High"]
    return {
        "customers": len(cust),
        "messages": len(msgs),
        "languages": msgs["language"].nunique(),
        "high_risk": len(high),
        "high_risk_pct": 100 * len(high) / len(cust),
        "clv_at_risk": float(high["clv_estimate_aed"].sum()),
        "expected_loss": float(cust["clv_at_risk"].sum()),
        "avg_score": float(cust["behaviour_score"].mean()),
        "churn_rate": float(cust["churned"].mean()),
        "premium_high": int(len(high[high["segment"].isin(["Premium", "Private"])])),
    }


# ---------------------------------------------------------------------------
# LIVE model evaluation (held-out splits, computed from shipped artefacts)
# ---------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def issue_eval() -> Dict[str, Any]:
    """Issue classifier on a stratified 25% hold-out + per-language parity."""
    df = load_messages()
    X_tr, X_te, y_tr, y_te = train_test_split(
        df["text"], df["issue_type"], test_size=0.25,
        random_state=SEED, stratify=df["issue_type"])
    model = issue_model()
    pred = model.predict(X_te)
    cm = confusion_matrix(y_te, pred, labels=ISSUE_LABELS)

    # Per-language accuracy on the SAME hold-out (fairness parity table).
    hold = df.loc[X_te.index].assign(pred=pred)
    by_lang = (hold.assign(correct=lambda d: d["pred"] == d["issue_type"])
               .groupby("language")
               .agg(n=("correct", "size"), accuracy=("correct", "mean"))
               .reset_index())
    by_lang["language_name"] = by_lang["language"].map(LANG_NAMES)

    return {
        "labels": ISSUE_LABELS,
        "cm": cm,
        "n_test": len(y_te),
        "accuracy": accuracy_score(y_te, pred),
        "macro_f1": f1_score(y_te, pred, average="macro"),
        "macro_precision": precision_score(y_te, pred, average="macro", zero_division=0),
        "macro_recall": recall_score(y_te, pred, average="macro", zero_division=0),
        "by_language": by_lang,
    }


@st.cache_data(show_spinner=False)
def churn_eval() -> Dict[str, Any]:
    """Calibrated churn LR on a stratified 25% hold-out: ROC + calibration."""
    df = load_customers()
    X = df[model_input_columns()]
    y = df["churned"].astype(int)
    X_tr, X_te, y_tr, y_te = train_test_split(
        X, y, test_size=0.25, random_state=SEED, stratify=y)
    model = churn_model()
    proba = model.predict_proba(X_te)[:, 1]
    pred = (proba >= 0.5).astype(int)
    fpr, tpr, _ = roc_curve(y_te, proba)
    frac_pos, mean_pred = calibration_curve(y_te, proba, n_bins=6, strategy="quantile")
    return {
        "n_test": len(y_te),
        "auc": roc_auc_score(y_te, proba),
        "accuracy": accuracy_score(y_te, pred),
        "precision": precision_score(y_te, pred, zero_division=0),
        "recall": recall_score(y_te, pred, zero_division=0),
        "f1": f1_score(y_te, pred, zero_division=0),
        "brier": float(np.mean((proba - y_te) ** 2)),
        "fpr": fpr.tolist(), "tpr": tpr.tolist(),
        "cal_true": frac_pos.tolist(), "cal_pred": mean_pred.tolist(),
        "test_scores": proba.tolist(), "test_labels": y_te.tolist(),
    }


@st.cache_data(show_spinner=False)
def fairness_by_region() -> pd.DataFrame:
    """Outcome audit by nationality_region.

    ``nationality_region`` is STRUCTURALLY excluded from the churn model
    (dropped in the ColumnTransformer); this audits outcomes anyway —
    demographic-parity style monitoring, exactly as in eval/m3/fairness_region.md.
    """
    df = scored_customers()
    out = (df.groupby("nationality_region")
             .agg(n=("customer_id", "size"),
                  mean_score=("behaviour_score", "mean"),
                  high_tier_rate=("risk_tier", lambda s: (s == "High").mean()),
                  actual_churn=("churned", "mean"))
             .reset_index())
    return out


def roi_estimate(c4: Dict[str, Any], c5: Dict[str, Any]) -> Dict[str, float]:
    """Transparent, assumption-labelled ROI for the decision panel."""
    action = c5["action"]
    uplift = UPLIFT_BY_ACTION.get(action, 0.0)
    cost = float(c5.get("offer_budget_aed") or ACTION_COST.get(action, 0))
    clv = float(c4.get("clv_estimate_aed", 0))
    risk = float(c4.get("fused_risk", 0))
    protected = clv * risk * uplift
    return {
        "uplift": uplift,
        "cost": cost,
        "value_protected": protected,
        "roi": (protected - cost) / cost if cost > 0 else float("inf"),
    }


# ---------------------------------------------------------------------------
# Session-scoped audit log (C6 human-in-the-loop records)
# ---------------------------------------------------------------------------
def audit_log() -> List[Dict[str, Any]]:
    return st.session_state.setdefault("audit_log", [])


def record_audit(event: str, journey: Dict[str, Any],
                 reviewer: str = "analyst", notes: str = "",
                 status: str = "pending") -> None:
    audit_log().append({
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "event": event,
        "status": status,
        "reviewer": reviewer,
        "notes": notes,
        "message_id": journey["c1"]["message_id"],
        "customer_id": journey["c1"]["customer_id"],
        "language": journey["c1"]["language"],
        "issue": journey["c2"]["issue_type"],
        "risk_tier": journey["c4"]["risk_tier"],
        "fused_risk": round(journey["c4"]["fused_risk"], 4),
        "action": journey["c5"]["action"],
        "budget_aed": journey["c5"]["offer_budget_aed"],
        "model_versions": {
            "m2": journey["c2"].get("model_version"),
            "m3": journey["c4"].get("model_version"),
            "m4": journey["c5"].get("llm_meta", {}).get("model"),
        },
        "latency_ms": round(journey.get("total_ms", 0), 1),
    })
