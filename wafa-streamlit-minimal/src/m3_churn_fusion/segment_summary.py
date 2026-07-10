"""Segment-level risk summary for the business report (Deliverable 4).

segment x risk-tier counts, mean CLV at risk, and churn-rate per segment.
Writes eval/m3/segment_summary.md (+ .csv).

Run:  python -m src.m3_churn_fusion.segment_summary
"""
from __future__ import annotations

import joblib

from .. import config
from ..utils.io import load_customers
from .schemas import model_input_columns


def _tier(s: float) -> str:
    if s >= config.RISK_TIER_HIGH:
        return "High"
    if s >= config.RISK_TIER_MEDIUM:
        return "Medium"
    return "Low"


def main() -> None:
    config.ensure_dirs()
    df = load_customers().copy()
    for b in config.BOOLEAN_FEATURES + ["churned"]:
        if df[b].dtype == object:
            df[b] = df[b].astype(str).str.lower().isin(["true", "1", "yes", "t"])

    model = joblib.load(config.M3_MODELS_DIR / config.M3_MODEL_FILE)
    df["score"] = model.predict_proba(df[model_input_columns()])[:, 1]
    df["risk_tier"] = df["score"].map(_tier)

    pivot = df.pivot_table(index="segment", columns="risk_tier",
                           values="customer_id", aggfunc="count",
                           fill_value=0)
    pivot = pivot.reindex(columns=["High", "Medium", "Low"], fill_value=0)
    clv_at_risk = (df[df["risk_tier"] == "High"]
                   .groupby("segment")["clv_estimate_aed"].agg(["count", "mean", "sum"]))

    lines = ["# Segment-level risk summary", "",
             "## Customers per segment x risk tier", "",
             "| segment | High | Medium | Low |", "|---|---|---|---|"]
    for seg, r in pivot.iterrows():
        lines.append(f"| {seg} | {int(r['High'])} | {int(r['Medium'])} | {int(r['Low'])} |")
    lines += ["", "## CLV at risk (High tier only)", "",
              "| segment | n high-risk | mean CLV (AED) | total CLV (AED) |",
              "|---|---|---|---|"]
    for seg, r in clv_at_risk.iterrows():
        lines.append(f"| {seg} | {int(r['count'])} | {r['mean']:,.0f} | {r['sum']:,.0f} |")

    out = config.M3_EVAL_DIR / "segment_summary.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    df[["customer_id", "segment", "score", "risk_tier",
        "clv_estimate_aed"]].to_csv(config.M3_EVAL_DIR / "segment_scores.csv",
                                    index=False)
    print(f"[m3.segment_summary] wrote {out}")


if __name__ == "__main__":
    main()
