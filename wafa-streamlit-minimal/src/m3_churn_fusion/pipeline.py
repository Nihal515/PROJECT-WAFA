"""M3 — Churn Model & Fusion. Public entry point: run_m3(c2, profile) -> C4.

Scores behavioural churn propensity with the trained (calibrated) LR, fuses it
with M2's text signal via the transparent rule, explains the score with exact
coefficient-based drivers, and applies the confirmed-leaver override input for
M4's dignified-goodbye pathway.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from .. import config
from ..contracts import validate_c2, validate_c3, validate_c4
from .fusion import fuse, is_confirmed_leaver
from .schemas import model_input_columns

_MODELS: Dict[str, Any] = {}


def _load_models():
    """Lazy-load (calibrated scorer, raw LR explainer). Cached for reuse."""
    if _MODELS:
        return _MODELS
    import joblib

    raw_path = config.M3_MODELS_DIR / config.M3_MODEL_FILE
    cal_path = config.M3_MODELS_DIR / config.M3_CALIBRATED_MODEL_FILE
    if not raw_path.exists():
        raise RuntimeError(
            "M3 churn model missing — run "
            "`python -m src.m3_churn_fusion.train_churn` first.")
    _MODELS["raw"] = joblib.load(raw_path)
    _MODELS["scorer"] = (joblib.load(cal_path) if cal_path.exists()
                         else _MODELS["raw"])
    _MODELS["version"] = ("churn_lr_calibrated-v1" if cal_path.exists()
                          else "churn_lr-v1")
    return _MODELS


def _profile_frame(profile: Dict[str, Any]):
    import pandas as pd

    row = {c: profile[c] for c in model_input_columns()}
    return pd.DataFrame([row], columns=model_input_columns())


def _drivers(profile: Dict[str, Any], top_n: int = 3) -> List[Dict[str, Any]]:
    """Exact linear explanation: impact_i = coef_i * transformed_value_i.

    One-hot segment columns are aggregated back to a single 'segment' driver.
    Positive impact pushes TOWARDS churn (log-odds contribution).
    """
    models = _load_models()
    pipe = models["raw"]
    ct = pipe.named_steps["features"]
    clf = pipe.named_steps["clf"]

    X = ct.transform(_profile_frame(profile))
    dense = X.toarray()[0] if hasattr(X, "toarray") else X[0]
    names = list(ct.get_feature_names_out())
    coefs = clf.coef_[0]

    impacts: Dict[str, float] = {}
    for name, coef, val in zip(names, coefs, dense):
        base = name.split("__", 1)[-1]
        for cat in config.CATEGORICAL_FEATURES:
            if base.startswith(f"{cat}_"):
                base = cat
                break
        impacts[base] = impacts.get(base, 0.0) + float(coef) * float(val)

    ranked = sorted(impacts.items(), key=lambda kv: abs(kv[1]), reverse=True)
    out = []
    for feature, impact in ranked[:top_n]:
        out.append({
            "feature": feature,
            "value": profile.get(feature),
            "impact": f"{impact:+.2f}",
            "direction": "increases risk" if impact > 0 else "decreases risk",
        })
    return out


def run_m3(c2: Dict[str, Any], profile: Dict[str, Any]) -> Dict[str, Any]:
    """Fuse text signals (C2) with the customer profile (C3) into risk (C4)."""
    validate_c2(c2)
    validate_c3(profile)
    models = _load_models()

    behaviour = round(
        float(models["scorer"].predict_proba(_profile_frame(profile))[0, 1]), 4)
    fused, tier, trace = fuse(behaviour, c2["churn_signal"],
                              c2["signal_confidence"])
    confirmed = is_confirmed_leaver(c2["explicit_departure"], profile)
    if confirmed:
        trace.append("override: explicit_departure AND behaviour "
                     "(salary stopped OR intl transfer spike) -> confirmed_leaver")

    guard_flags = ["nationality_excluded_from_model"]
    if confirmed:
        guard_flags.append("confirmed_leaver_detected")
    if (tier == "High" and float(c2["signal_confidence"])
            < config.HIGH_RISK_LOW_CONF_TEXT_SIGNAL_CONF):
        guard_flags.append("high_risk_on_low_confidence_text")

    c4 = {
        "customer_id": profile["customer_id"],
        "message_id": c2["message_id"],
        "behaviour_score": behaviour,
        "text_signal": c2["churn_signal"],
        "fused_risk": round(float(fused), 4),
        "risk_tier": tier,
        "confirmed_leaver": confirmed,
        "drivers": _drivers(profile),
        "segment": profile["segment"],
        "clv_estimate_aed": profile["clv_estimate_aed"],
        "fusion_trace": trace,
        "model_version": models["version"],
        "guard_flags": guard_flags,
    }
    return validate_c4(c4)


# Alias for the dashboard skeleton (implementation.md §8): m3.run(c2, profile)
run = run_m3

__all__ = ["run_m3", "run"]
