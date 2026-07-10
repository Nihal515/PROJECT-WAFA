"""Fairness audit: churn scores must not proxy nationality_region.

nationality_region is excluded from the model by construction; this audit
verifies the OUTCOME too — mean score and High-tier rate per region should be
approximately even. Writes eval/m3/fairness_region.md.

Run:  python -m src.m3_churn_fusion.fairness
"""
from __future__ import annotations

import joblib

from .. import config
from ..utils.io import load_customers
from .schemas import model_input_columns


def main() -> None:
    config.ensure_dirs()
    df = load_customers().copy()
    for b in config.BOOLEAN_FEATURES:
        if df[b].dtype == object:
            df[b] = df[b].astype(str).str.lower().isin(["true", "1", "yes", "t"])

    model = joblib.load(config.M3_MODELS_DIR / config.M3_MODEL_FILE)
    df["score"] = model.predict_proba(df[model_input_columns()])[:, 1]
    df["high_tier"] = df["score"] >= config.FAIRNESS_HIGH_RISK_THRESHOLD

    g = df.groupby("nationality_region").agg(
        n=("customer_id", "count"),
        mean_score=("score", "mean"),
        high_tier_rate=("high_tier", "mean"),
    ).reset_index()
    spread = float(g["mean_score"].max() - g["mean_score"].min())

    lines = [
        "# Fairness audit — churn score by nationality_region",
        "",
        "`nationality_region` is structurally excluded from the model "
        "(`remainder='drop'` in the ColumnTransformer); this table audits the "
        "outcome anyway.",
        "",
        "| region | n | mean score | High-tier rate |",
        "|---|---|---|---|",
    ]
    for _, r in g.iterrows():
        lines.append(f"| {r['nationality_region']} | {int(r['n'])} | "
                     f"{r['mean_score']:.3f} | {r['high_tier_rate']:.1%} |")
    lines += ["", f"Max spread in mean score across regions: **{spread:.3f}**.",
              "If this spread is large, investigate feature leakage "
              "(a behavioural feature correlating with region)."]
    out = config.M3_EVAL_DIR / "fairness_region.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"[m3.fairness] wrote {out} (spread={spread:.3f})")


if __name__ == "__main__":
    main()
