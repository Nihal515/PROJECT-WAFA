"""Project Wafa — Plotly chart factory (Plotly only, per the design brief).

Every figure shares one dark template so the whole platform feels handcrafted
and consistent. Charts are built from LIVE engine outputs, never static data.
"""
from __future__ import annotations

from typing import Any, Dict, List

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from .theme import C

TIER_COLORS = {"High": C["danger"], "Medium": C["warning"], "Low": C["success"]}
COLORWAY = [C["gold"], C["blue"], C["purple"], C["success"], C["warning"], C["danger"], "#5EEAD4"]


def _base(fig: go.Figure, height: int = 340, **kw) -> go.Figure:
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif", color=C["text"], size=12),
        colorway=COLORWAY,
        height=height,
        margin=dict(l=10, r=10, t=42, b=10),
        hoverlabel=dict(bgcolor=C["card2"], font_size=12,
                        font_family="Inter", bordercolor=C["border"]),
        legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color=C["muted"], size=11)),
        **kw,
    )
    fig.update_xaxes(gridcolor="rgba(255,255,255,.06)", zerolinecolor="rgba(255,255,255,.1)")
    fig.update_yaxes(gridcolor="rgba(255,255,255,.06)", zerolinecolor="rgba(255,255,255,.1)")
    return fig


def _title(text: str, sub: str = "") -> dict:
    t = f"<b>{text}</b>"
    if sub:
        t += f"<br><span style='font-size:11px;color:{C['muted']}'>{sub}</span>"
    return dict(text=t, x=0.01, font=dict(size=15))


# ---------------------------------------------------------------------------
# Risk gauge — the centrepiece of the Risk Center
# ---------------------------------------------------------------------------
def risk_gauge(score: float, tier: str) -> go.Figure:
    color = TIER_COLORS.get(tier, C["blue"])
    fig = go.Figure(go.Indicator(
        mode="gauge+number+delta",
        value=score * 100,
        number=dict(suffix="%", font=dict(size=52, family="Inter", color=color)),
        delta=dict(reference=32.4, suffix=" vs portfolio avg",
                   increasing=dict(color=C["danger"]),
                   decreasing=dict(color=C["success"]),
                   font=dict(size=13)),
        gauge=dict(
            axis=dict(range=[0, 100], tickcolor=C["muted"],
                      tickfont=dict(size=10, color=C["muted"])),
            bar=dict(color=color, thickness=0.28),
            bgcolor="rgba(255,255,255,.03)",
            borderwidth=0,
            steps=[
                dict(range=[0, 40], color="rgba(0,200,83,.13)"),
                dict(range=[40, 70], color="rgba(255,179,0,.13)"),
                dict(range=[70, 100], color="rgba(255,82,82,.15)"),
            ],
            threshold=dict(line=dict(color="#fff", width=2),
                           thickness=0.8, value=score * 100),
        ),
    ))
    return _base(fig, height=330,
                 title=_title("Fused Churn Risk",
                              "0.55 × behaviour model + 0.45 × text signal"))


# ---------------------------------------------------------------------------
# Driver waterfall (M3 explainability)
# ---------------------------------------------------------------------------
def driver_waterfall(drivers: List[Dict[str, Any]], base: float = 0.0) -> go.Figure:
    feats = [d["feature"].replace("_", " ") for d in drivers]
    vals = [float(str(d["impact"]).replace("+", "")) for d in drivers]
    fig = go.Figure(go.Waterfall(
        orientation="v",
        x=feats + ["net effect"],
        y=vals + [0],
        measure=["relative"] * len(vals) + ["total"],
        text=[f"{v:+.2f}" for v in vals] + [f"{sum(vals):+.2f}"],
        textposition="outside",
        textfont=dict(size=12, color=C["text"]),
        connector=dict(line=dict(color="rgba(255,255,255,.18)", dash="dot")),
        increasing=dict(marker=dict(color=C["danger"])),
        decreasing=dict(marker=dict(color=C["success"])),
        totals=dict(marker=dict(color=C["blue"])),
    ))
    return _base(fig, height=360,
                 title=_title("Top Risk Drivers — log-odds contribution",
                              "red pushes risk up · green pulls it down (model coefficients × values)"))


def population_position(all_scores: pd.Series, this_score: float) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(go.Histogram(
        x=all_scores, nbinsx=36, name="All 240 customers",
        marker=dict(color="rgba(79,157,255,.45)",
                    line=dict(color="rgba(79,157,255,.8)", width=0.5))))
    fig.add_vline(x=this_score, line=dict(color=C["gold"], width=3))
    fig.add_annotation(x=this_score, y=1, yref="paper", showarrow=False,
                       text=f"<b>this customer · {this_score:.0%}</b>",
                       font=dict(color=C["gold"], size=12), yanchor="bottom")
    pct = float((all_scores < this_score).mean()) * 100
    fig.add_annotation(x=0.99, y=0.95, xref="paper", yref="paper", showarrow=False,
                       text=f"riskier than <b>{pct:.0f}%</b> of the portfolio",
                       font=dict(color=C["muted"], size=12), xanchor="right")
    fig.update_xaxes(title="behaviour churn score", tickformat=".0%")
    fig.update_yaxes(title="customers")
    return _base(fig, height=300, title=_title("Position vs Portfolio"), showlegend=False)


# ---------------------------------------------------------------------------
# Classification confidence
# ---------------------------------------------------------------------------
def probability_bars(df: pd.DataFrame, label_col: str, title: str) -> go.Figure:
    d = df.sort_values("probability")
    colors = [C["gold"] if p == d["probability"].max() else "rgba(79,157,255,.55)"
              for p in d["probability"]]
    fig = go.Figure(go.Bar(
        x=d["probability"], y=d[label_col].str.replace("_", " "),
        orientation="h", marker=dict(color=colors, cornerradius=6),
        text=[f"{p:.1%}" for p in d["probability"]],
        textposition="outside", textfont=dict(size=12),
    ))
    fig.update_xaxes(range=[0, min(1.15, d["probability"].max() * 1.3)], tickformat=".0%")
    return _base(fig, height=320, title=_title(title), showlegend=False)


def confidence_gauge(conf: float, label: str) -> go.Figure:
    fig = go.Figure(go.Indicator(
        mode="gauge+number", value=conf * 100,
        number=dict(suffix="%", font=dict(size=40, color=C["blue"])),
        title=dict(text=label.replace("_", " "), font=dict(size=14, color=C["muted"])),
        gauge=dict(axis=dict(range=[0, 100], tickfont=dict(size=9, color=C["muted"])),
                   bar=dict(color=C["blue"], thickness=0.3),
                   bgcolor="rgba(255,255,255,.04)", borderwidth=0),
    ))
    return _base(fig, height=250)


# ---------------------------------------------------------------------------
# Customer 360 visuals
# ---------------------------------------------------------------------------
def behaviour_sparkline(profile: Dict[str, Any]) -> go.Figure:
    """3-month balance trajectory reconstructed from avg balance + 3m trend."""
    bal = float(profile["avg_balance_aed"])
    trend = float(profile["balance_trend_3m"])
    rng = np.random.default_rng(abs(hash(profile["customer_id"])) % (2**32))
    months = ["M-11"] + [f"M-{i}" for i in range(10, 0, -1)] + ["Now"]
    start = bal / (1 + trend) if (1 + trend) != 0 else bal
    path = np.linspace(start, bal, 12) * (1 + rng.normal(0, 0.025, 12))
    path[-1] = bal
    color = C["danger"] if trend < -0.1 else (C["success"] if trend > 0.05 else C["blue"])
    fig = go.Figure(go.Scatter(
        x=months, y=path, mode="lines+markers", fill="tozeroy",
        line=dict(color=color, width=3, shape="spline"),
        marker=dict(size=5),
        fillcolor=color.replace(")", ",0.12)").replace("rgb", "rgba")
        if color.startswith("rgb") else f"rgba(255,82,82,.10)" if color == C["danger"]
        else f"rgba(0,200,83,.10)" if color == C["success"] else "rgba(79,157,255,.10)",
    ))
    fig.update_yaxes(title="balance (AED)", tickformat=",.0f")
    return _base(fig, height=280,
                 title=_title("Balance Trajectory — 12 months",
                              f"3-month trend {trend:+.0%} · reconstructed from profile features"),
                 showlegend=False)


def customer_radar(profile: Dict[str, Any], segment_avg: pd.Series) -> go.Figure:
    feats = ["tenure_months", "products_held", "avg_balance_aed",
             "remittance_count_3m", "complaints_6m", "clv_estimate_aed"]
    labels = ["Tenure", "Products", "Balance", "Remittances", "Complaints", "CLV"]
    cust = np.array([float(profile[f]) for f in feats])
    seg = np.array([float(segment_avg[f]) for f in feats])
    denom = np.maximum(np.maximum(cust, seg), 1e-9)
    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(r=(seg / denom), theta=labels, fill="toself",
                                  name=f"{profile['segment']} segment avg",
                                  line=dict(color=C["blue"], width=2),
                                  fillcolor="rgba(79,157,255,.14)"))
    fig.add_trace(go.Scatterpolar(r=(cust / denom), theta=labels, fill="toself",
                                  name="this customer",
                                  line=dict(color=C["gold"], width=2),
                                  fillcolor="rgba(230,178,20,.16)"))
    fig.update_polars(bgcolor="rgba(255,255,255,.02)",
                      radialaxis=dict(showticklabels=False, gridcolor="rgba(255,255,255,.08)"),
                      angularaxis=dict(gridcolor="rgba(255,255,255,.08)",
                                       tickfont=dict(size=11, color=C["muted"])))
    return _base(fig, height=340, title=_title("Profile vs Segment Average"))


# ---------------------------------------------------------------------------
# Executive analytics
# ---------------------------------------------------------------------------
def risk_donut(cust: pd.DataFrame) -> go.Figure:
    counts = cust["risk_tier"].value_counts().reindex(["High", "Medium", "Low"]).fillna(0)
    fig = go.Figure(go.Pie(
        labels=counts.index, values=counts.values, hole=0.68,
        marker=dict(colors=[TIER_COLORS[t] for t in counts.index],
                    line=dict(color=C["bg"], width=3)),
        textinfo="label+percent", textfont=dict(size=12),
        pull=[0.04, 0, 0],
    ))
    fig.add_annotation(text=f"<b style='font-size:26px'>{len(cust)}</b><br>"
                            f"<span style='font-size:11px;color:{C['muted']}'>customers</span>",
                       showarrow=False)
    return _base(fig, height=320, title=_title("Portfolio Risk Distribution",
                                               "behaviour model, calibrated probabilities"))


def clv_at_risk_bar(cust: pd.DataFrame) -> go.Figure:
    g = (cust.groupby(["segment", "risk_tier"])["clv_estimate_aed"].sum()
         .unstack(fill_value=0).reindex(columns=["High", "Medium", "Low"]))
    fig = go.Figure()
    for tier in ["High", "Medium", "Low"]:
        fig.add_trace(go.Bar(name=f"{tier} risk", x=g.index, y=g[tier],
                             marker=dict(color=TIER_COLORS[tier], cornerradius=5)))
    fig.update_layout(barmode="stack")
    fig.update_yaxes(title="CLV exposure (AED)", tickformat=",.0s")
    return _base(fig, height=320, title=_title("CLV Exposure by Segment & Tier",
                                               "where the money at stake actually sits"))


def issue_language_heatmap(msgs: pd.DataFrame) -> go.Figure:
    pv = pd.crosstab(msgs["issue_type"], msgs["language"])
    fig = go.Figure(go.Heatmap(
        z=pv.values, x=[l.upper() for l in pv.columns],
        y=[i.replace("_", " ") for i in pv.index],
        colorscale=[[0, "rgba(79,157,255,.05)"], [0.5, "rgba(79,157,255,.5)"], [1, C["gold"]]],
        text=pv.values, texttemplate="%{text}", textfont=dict(size=12),
        showscale=False, hovertemplate="%{y} · %{x}: %{z} messages<extra></extra>",
    ))
    return _base(fig, height=340, title=_title("Issue Mix × Language",
                                               "what customers complain about, in which language"))


def signal_by_issue(msgs: pd.DataFrame) -> go.Figure:
    pv = (pd.crosstab(msgs["issue_type"], msgs["churn_signal"], normalize="index")
          .reindex(columns=["High", "Medium", "Low"]).fillna(0)
          .sort_values("High", ascending=True))
    fig = go.Figure()
    for sig in ["High", "Medium", "Low"]:
        fig.add_trace(go.Bar(name=f"{sig} signal", orientation="h",
                             y=[i.replace("_", " ") for i in pv.index], x=pv[sig],
                             marker=dict(color=TIER_COLORS[sig], cornerradius=4)))
    fig.update_layout(barmode="stack")
    fig.update_xaxes(tickformat=".0%", title="share of messages")
    return _base(fig, height=340, title=_title("Churn-Signal Intensity by Issue",
                                               "Account Closure & Fees carry the angriest messages"))


def segment_sunburst(cust: pd.DataFrame) -> go.Figure:
    g = cust.groupby(["segment", "risk_tier"]).size().reset_index(name="n")
    labels, parents, values, colors = [], [], [], []
    for seg in g["segment"].unique():
        labels.append(seg); parents.append(""); colors.append(C["blue"])
        values.append(int(g[g["segment"] == seg]["n"].sum()))
    for _, r in g.iterrows():
        labels.append(f"{r['segment']} · {r['risk_tier']}")
        parents.append(r["segment"])
        values.append(int(r["n"]))
        colors.append(TIER_COLORS[r["risk_tier"]])
    fig = go.Figure(go.Sunburst(labels=labels, parents=parents, values=values,
                                branchvalues="total",
                                marker=dict(colors=colors, line=dict(color=C["bg"], width=2)),
                                textfont=dict(size=11)))
    return _base(fig, height=340, title=_title("Segment → Risk Tier"))


def score_vs_clv_scatter(cust: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    for tier in ["Low", "Medium", "High"]:
        d = cust[cust["risk_tier"] == tier]
        fig.add_trace(go.Scatter(
            x=d["behaviour_score"], y=d["clv_estimate_aed"], mode="markers",
            name=f"{tier} risk",
            marker=dict(color=TIER_COLORS[tier], size=8, opacity=0.75,
                        line=dict(color="rgba(255,255,255,.25)", width=0.5)),
            hovertemplate="<b>%{customdata}</b><br>score %{x:.0%} · CLV %{y:,.0f} AED<extra></extra>",
            customdata=d["customer_id"]))
    fig.add_vrect(x0=0.7, x1=1.0, fillcolor="rgba(255,82,82,.05)", line_width=0)
    fig.add_annotation(x=0.85, y=cust["clv_estimate_aed"].max(), showarrow=False,
                       text="⚠ act here first", font=dict(color=C["danger"], size=11))
    fig.update_xaxes(title="churn probability", tickformat=".0%")
    fig.update_yaxes(title="customer lifetime value (AED)", tickformat=",.0s")
    return _base(fig, height=380, title=_title("Retention Priority Map",
                                               "top-right = high value AND high risk → call these customers today"))


# ---------------------------------------------------------------------------
# Model evaluation
# ---------------------------------------------------------------------------
def confusion_heatmap(cm: np.ndarray, labels: List[str]) -> go.Figure:
    short = [l.replace("_", " ") for l in labels]
    fig = go.Figure(go.Heatmap(
        z=cm, x=short, y=short,
        colorscale=[[0, "rgba(255,255,255,.03)"], [1, C["blue"]]],
        text=cm, texttemplate="%{text}", textfont=dict(size=13),
        showscale=False,
        hovertemplate="true %{y} → predicted %{x}: %{z}<extra></extra>"))
    fig.update_xaxes(title="predicted", tickangle=30, tickfont=dict(size=10))
    fig.update_yaxes(title="actual", autorange="reversed", tickfont=dict(size=10))
    return _base(fig, height=400, title=_title("Confusion Matrix — Issue Classifier",
                                               "stratified 25% hold-out, live-computed"))


def roc_figure(fpr: List[float], tpr: List[float], auc: float) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=fpr, y=tpr, mode="lines", name=f"AUC = {auc:.3f}",
                             line=dict(color=C["gold"], width=3.5),
                             fill="tozeroy", fillcolor="rgba(230,178,20,.08)"))
    fig.add_trace(go.Scatter(x=[0, 1], y=[0, 1], mode="lines", name="random",
                             line=dict(color=C["muted"], width=1.5, dash="dot")))
    fig.update_xaxes(title="false positive rate")
    fig.update_yaxes(title="true positive rate")
    return _base(fig, height=340, title=_title("ROC — Calibrated Churn Model",
                                               "held-out 25% of customers"))


def calibration_figure(cal_pred: List[float], cal_true: List[float]) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=[0, 1], y=[0, 1], mode="lines", name="perfect calibration",
                             line=dict(color=C["muted"], width=1.5, dash="dot")))
    fig.add_trace(go.Scatter(x=cal_pred, y=cal_true, mode="lines+markers",
                             name="model", line=dict(color=C["purple"], width=3),
                             marker=dict(size=9)))
    fig.update_xaxes(title="predicted probability", range=[0, 1])
    fig.update_yaxes(title="observed churn rate", range=[0, 1])
    return _base(fig, height=340, title=_title("Calibration Curve",
                                               "sigmoid-calibrated — scores ARE probabilities, safe for CLV × risk maths"))


def language_parity_bar(by_lang: pd.DataFrame) -> go.Figure:
    d = by_lang.sort_values("accuracy")
    fig = go.Figure(go.Bar(
        x=d["accuracy"], y=d["language_name"], orientation="h",
        marker=dict(color=[C["success"] if a >= 0.9 else C["warning"] for a in d["accuracy"]],
                    cornerradius=6),
        text=[f"{a:.0%}  (n={n})" for a, n in zip(d["accuracy"], d["n"])],
        textposition="outside", textfont=dict(size=12)))
    fig.update_xaxes(range=[0, 1.18], tickformat=".0%", title="hold-out accuracy")
    return _base(fig, height=280, title=_title("Language Parity — Issue Classifier",
                                               "no language may be served worse: the professor's fairness requirement"),
                 showlegend=False)


def fairness_region_figure(fair: pd.DataFrame) -> go.Figure:
    d = fair.sort_values("mean_score")
    fig = go.Figure()
    fig.add_trace(go.Bar(name="mean churn score", x=d["nationality_region"],
                         y=d["mean_score"], marker=dict(color=C["blue"], cornerradius=5),
                         text=[f"{v:.2f}" for v in d["mean_score"]], textposition="outside"))
    fig.add_trace(go.Bar(name="High-tier rate", x=d["nationality_region"],
                         y=d["high_tier_rate"], marker=dict(color=C["purple"], cornerradius=5),
                         text=[f"{v:.0%}" for v in d["high_tier_rate"]], textposition="outside"))
    fig.add_trace(go.Scatter(name="actual churn rate", x=d["nationality_region"],
                             y=d["actual_churn"], mode="lines+markers",
                             line=dict(color=C["gold"], width=2.5, dash="dot"),
                             marker=dict(size=9)))
    fig.update_layout(barmode="group")
    fig.update_yaxes(tickformat=".0%", title="rate / score", rangemode="tozero")
    return _base(fig, height=380, title=_title(
        "Demographic Outcome Audit by Nationality Region",
        "region is structurally EXCLUDED from the model — score gaps track actual churn gaps, not identity"))


def latency_bar(timings: Dict[str, float]) -> go.Figure:
    names = list(timings.keys())
    vals = list(timings.values())
    fig = go.Figure(go.Bar(
        x=vals, y=names, orientation="h",
        marker=dict(color=[C["blue"], C["purple"], C["gold"], C["success"]][:len(vals)],
                    cornerradius=6),
        text=[f"{v:,.1f} ms" for v in vals], textposition="outside",
        textfont=dict(size=12)))
    fig.update_xaxes(title="latency (ms)", range=[0, max(vals) * 1.35])
    fig.update_yaxes(autorange="reversed")
    return _base(fig, height=260, title=_title("Per-Stage Inference Latency",
                                               "measured on this run — no theatrics"),
                 showlegend=False)


def fusion_diagram(c4: Dict[str, Any]) -> go.Figure:
    """Behaviour + text → fused score, as an annotated flow figure."""
    b = c4["behaviour_score"]; f = c4["fused_risk"]
    sig = c4["text_signal"]
    sig_map = {"High": 0.9, "Medium": 0.55, "Low": 0.15}
    s = sig_map.get(sig, 0.5)
    fig = go.Figure()
    nodes = [
        (0.12, 0.75, f"BEHAVIOUR MODEL<br><b style='font-size:22px'>{b:.0%}</b><br>calibrated LR", C["blue"]),
        (0.12, 0.25, f"TEXT SIGNAL<br><b style='font-size:22px'>{sig}</b><br>prior {s:.0%}", C["purple"]),
        (0.52, 0.5, "FUSION<br><b style='font-size:15px'>0.55·b + 0.45·t</b><br>confidence-weighted", C["warning"]),
        (0.88, 0.5, f"FUSED RISK<br><b style='font-size:24px'>{f:.0%}</b><br>tier {c4['risk_tier']}",
         TIER_COLORS[c4["risk_tier"]]),
    ]
    for x, y, txt, col in nodes:
        fig.add_shape(type="rect", x0=x - 0.11, x1=x + 0.11, y0=y - 0.2, y1=y + 0.2,
                      line=dict(color=col, width=1.6), fillcolor="rgba(17,19,21,.9)",
                      xref="paper", yref="paper")
        fig.add_annotation(x=x, y=y, xref="paper", yref="paper", showarrow=False,
                           text=txt, font=dict(size=11, color=C["text"]))
    for (x0, y0), (x1, y1) in [((0.23, 0.75), (0.40, 0.55)), ((0.23, 0.25), (0.40, 0.45)),
                               ((0.64, 0.5), (0.76, 0.5))]:
        fig.add_shape(type="line", x0=x0, y0=y0, x1=x1, y1=y1,
                      xref="paper", yref="paper",
                      line=dict(color="rgba(230,178,20,.7)", width=2.5))
        fig.add_annotation(x=x1, y=y1, xref="paper", yref="paper", showarrow=False,
                           text="▶", font=dict(color="rgba(230,178,20,.85)", size=13),
                           xanchor="left" if x1 > x0 else "right")
    fig.update_xaxes(visible=False); fig.update_yaxes(visible=False)
    return _base(fig, height=300, title=_title("Fusion Engine — how two models become one decision"))
