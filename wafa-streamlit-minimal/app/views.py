"""Project Wafa — page renderers.

Nine views over one real pipeline. Each page reads either the last journey
stored in ``st.session_state['journey']`` or portfolio-level engine outputs.
"""
from __future__ import annotations

import json

import pandas as pd
import streamlit as st

from . import charts, components as ui, engine
from .theme import C

PLOTLY_CFG = {"displayModeBar": False}


def _plot(fig):
    st.plotly_chart(fig, width="stretch", config=PLOTLY_CFG)


def _journey():
    return st.session_state.get("journey")


def _need_journey_notice():
    st.markdown(f"""
    <div class="wafa-card" style="text-align:center;padding:44px">
      <div style="font-size:2.4rem">🛰️</div>
      <div style="font-weight:800;font-size:1.15rem;margin-top:6px">No live analysis yet</div>
      <div style="color:{C['muted']};margin-top:6px">
        Run a message through <b>AI Analysis</b> first — try a one-click professor demo scenario.
      </div>
    </div>""", unsafe_allow_html=True)


# ===========================================================================
# 1 · COMMAND CENTER
# ===========================================================================
def command_center():
    ui.hero()
    j = _journey()
    ui.status_bar(j["total_ms"] if j else None)

    k = engine.portfolio_kpis()
    ui.section("Today's Portfolio Pulse", "live-scored across the full customer base")
    ui.kpi_row([
        ui.kpi_card("Messages Processed", f"{k['messages']:,}", icon="💬",
                    sub=f"{k['languages']} languages · AR · EN · HI · TL", accent="blue"),
        ui.kpi_card("High-Risk Customers", f"{k['high_risk']}", icon="🚨",
                    sub=f"{k['high_risk_pct']:.0f}% of portfolio · {k['premium_high']} are Premium/Private",
                    accent="red"),
        ui.kpi_card("CLV at Risk", f"{k['clv_at_risk']/1e6:.2f}M AED", icon="💰",
                    sub="lifetime value held by High-tier customers", accent="gold"),
        ui.kpi_card("Expected Loss", f"{k['expected_loss']/1e6:.2f}M AED", icon="📉",
                    sub="Σ probability × CLV — what the Retention Engine defends", accent="purple"),
    ])
    ui.kpi_row([
        ui.kpi_card("Avg Churn Score", f"{k['avg_score']:.0%}", icon="📊",
                    sub="calibrated probability, portfolio mean", accent="blue"),
        ui.kpi_card("Historical Churn Rate", f"{k['churn_rate']:.0%}", icon="🕰️",
                    sub="ground truth in the customer base", accent="amber"),
        ui.kpi_card("Human Approvals Logged", f"{len(engine.audit_log())}", icon="👤",
                    sub="C6 review records this session — nothing sends without one", accent="green"),
        ui.kpi_card("Pipeline Latency", f"{j['total_ms']:,.0f} ms" if j else "—", icon="⚡",
                    sub="last full M1→M4 journey, measured" if j else "run a demo scenario",
                    accent="gold"),
    ])

    cust = engine.scored_customers()
    ui.section("Where the Risk Lives")
    c1, c2 = st.columns([1, 1.35])
    with c1:
        _plot(charts.risk_donut(cust))
    with c2:
        _plot(charts.clv_at_risk_bar(cust))

    ui.section("Retention Priority Map", "every dot is a customer scored by the calibrated model")
    _plot(charts.score_vs_clv_scatter(cust))
    st.markdown(
        f"""<div class="wafa-card" style="font-size:.9rem;color:{C['muted']}">
        💡 <b style="color:{C['text']}">Executive insight:</b> the top-right quadrant is the whole
        business case — <b style="color:{C['gold']}">{len(cust[(cust.risk_tier=='High') & (cust.clv_estimate_aed>cust.clv_estimate_aed.median())])}
        high-value customers</b> sit above 70% churn probability. Saving even a fraction of their
        {cust[cust.risk_tier=='High'].clv_estimate_aed.sum()/1e6:.1f}M AED combined CLV pays for the
        entire platform. The Decision Engine ranks them for outreach automatically.</div>""",
        unsafe_allow_html=True)
    ui.footer()


# ===========================================================================
# 2 · AI ANALYSIS (intake → thinking → language/classification/entities)
# ===========================================================================
def ai_analysis():
    ui.section("AI Message Intake", "paste any message in Arabic, English, Hindi or Tagalog")

    st.markdown('<div style="margin-bottom:8px;color:#A8B0B9;font-size:.84rem">'
                '🎓 <b style="color:#E6B214">Professor Demo Mode</b> — one click runs the '
                'entire live pipeline on a scenario chosen to exercise a different decision branch:'
                '</div>', unsafe_allow_html=True)
    cols = st.columns(len(engine.DEMO_SCENARIOS))
    clicked = None
    for col, sc in zip(cols, engine.DEMO_SCENARIOS):
        with col:
            if st.button(f"{sc['icon']} {sc['title']}", key=f"demo_{sc['key']}",
                         width="stretch", type="secondary",
                         help=sc["desc"]):
                clicked = sc

    profiles = engine.profiles_by_id()
    with st.container():
        c1, c2 = st.columns([2.6, 1])
        with c1:
            text = st.text_area("Customer message", height=120,
                                placeholder="e.g.  الرسوم مرتفعة جدا وأنا أفكر في ترك البنك",
                                label_visibility="collapsed",
                                key="intake_text")
        with c2:
            customer_id = st.selectbox("Customer", sorted(profiles.keys()),
                                       index=sorted(profiles.keys()).index("FB1067"))
            lang = st.selectbox("Language", ["auto-detect", "en", "ar", "hi", "tl"])
            run = st.button("⚡ Analyze Message", width="stretch")

    if clicked:
        with st.spinner(""):
            j = engine.run_timed_journey(clicked["text"], clicked["customer_id"],
                                         language=clicked["language"])
        st.session_state["journey"] = j
        engine.record_audit("pipeline_run", j, status="pending review")
        ui.thinking_animation(j["timings_ms"])
    elif run and text.strip():
        with st.spinner(""):
            j = engine.run_timed_journey(
                text.strip(), customer_id,
                language=None if lang == "auto-detect" else lang)
        st.session_state["journey"] = j
        engine.record_audit("pipeline_run", j, status="pending review")
        ui.thinking_animation(j["timings_ms"])
    elif run:
        st.warning("Please paste a customer message first.")

    j = _journey()
    if not j:
        _need_journey_notice()
        return

    c1, c2, c4 = j["c1"], j["c2"], j["c4"]
    is_ar = c1["language"] == "ar"

    ui.section("Live Understanding", f"message {c1['message_id']} · customer {c1['customer_id']}")
    ui.kpi_row([
        ui.kpi_card("Detected Language",
                    engine.LANG_NAMES.get(c1["language"], c1["language"]).upper(),
                    icon="🌐", sub=f"confidence {c1['lang_confidence']:.0%}", accent="blue"),
        ui.kpi_card("Predicted Issue", c2["issue_type"].replace("_", " "), icon="🏷️",
                    sub=f"confidence {c2['issue_confidence']:.0%}", accent="gold"),
        ui.kpi_card("Churn Signal", c2["churn_signal"], icon="📣",
                    sub=f"confidence {c2['signal_confidence']:.0%}",
                    accent={"High": "red", "Medium": "amber", "Low": "green"}[c2["churn_signal"]]),
        ui.kpi_card("Explicit Departure", "YES ✈️" if c2["explicit_departure"] else "No",
                    icon="🛂", sub="triggers the dignified-goodbye pathway" if c2["explicit_departure"]
                    else "no leaving-the-country phrase found",
                    accent="red" if c2["explicit_departure"] else "green"),
    ])

    t1, t2, t3, t4 = st.tabs(["🌐 Language Intelligence", "🏷️ Issue Classification",
                              "🔎 Entity Intelligence", "🧾 Contract Payloads"])
    with t1:
        a, b = st.columns(2)
        with a:
            st.markdown(f"**Original message** · `{c1['language']}`")
            ui.message_panel(c1["text_raw"], rtl=is_ar)
        with b:
            st.markdown("**English gloss** *(display-only — M2 classifies the raw text)*")
            ui.message_panel(c1["display_en"])
        _plot(charts.probability_bars(engine.signal_probabilities(c1["text_raw"]),
                                      "signal", "Churn-Signal Probability Distribution"))
    with t2:
        a, b = st.columns([1, 1.5])
        with a:
            _plot(charts.confidence_gauge(c2["issue_confidence"], c2["issue_type"]))
        with b:
            _plot(charts.probability_bars(engine.issue_probabilities(c1["text_raw"]),
                                          "issue", "Top Issue Probabilities — all 7 classes"))
        if c2.get("guard_flags"):
            ui.trace_rows([f"🛡️ guard flag · <b>{f}</b>" for f in c2["guard_flags"]], "gold")
    with t3:
        ui.entity_chips(c2["entities"])
        st.markdown(f'<div style="color:{C["muted"]};font-size:.82rem;margin-top:8px">'
                    'Rule-based NER over the raw text: banking products, AED amounts, '
                    'remittance destinations and dates — every extraction is deterministic '
                    'and auditable.</div>', unsafe_allow_html=True)
    with t4:
        a, b = st.columns(2)
        a.markdown("**C1 · Enriched Message (M1 → M2)**")
        a.json(c1)
        a.markdown("**C2 · Text Signals (M2 → M3)**")
        a.json(c2)
        b.markdown("**C4 · Risk Assessment (M3 → M4)**")
        b.json(c4)
        b.markdown("**C5 · Outreach Decision (M4 → M5)**")
        b.json(j["c5"])
    ui.footer()


# ===========================================================================
# 3 · CUSTOMER 360
# ===========================================================================
def customer_360():
    cust = engine.scored_customers()
    j = _journey()
    default = j["c1"]["customer_id"] if j else "FB1067"
    ids = sorted(cust["customer_id"])
    ui.section("Customer 360", "full behavioural profile with model-scored risk")
    cid = st.selectbox("🔍 Global search — Customer ID", ids,
                       index=ids.index(default) if default in ids else 0)
    row = cust[cust["customer_id"] == cid].iloc[0]
    p = row.to_dict()

    seg_icon = {"Private": "👑", "Premium": "💎", "Mass": "👤"}.get(p["segment"], "👤")
    st.markdown(f"""
    <div class="wafa-card" style="display:flex;gap:22px;align-items:center">
      <div style="width:74px;height:74px;border-radius:50%;flex:none;
                  background:linear-gradient(135deg,{C['gold']},{C['blue']});
                  display:flex;align-items:center;justify-content:center;font-size:2rem">{seg_icon}</div>
      <div style="flex:1">
        <div style="font-weight:800;font-size:1.3rem">{cid}
          <span class="chip blue" style="margin-left:10px">{p['segment']} segment</span>
          <span class="chip purple">{p['nationality_region'].replace('_',' ')}</span>
          {ui.tier_badge(p['risk_tier'])}
        </div>
        <div style="color:{C['muted']};font-size:.86rem;margin-top:6px">
          Tenure <b style="color:{C['text']}">{int(p['tenure_months'])} months</b> ·
          Products <b style="color:{C['text']}">{int(p['products_held'])}</b> ·
          Salary credit <b style="color:{C['text']}">{'active ✓' if p['salary_credit_active'] else 'inactive ✗'}</b> ·
          Historical outcome <b style="color:{C['text']}">{'churned' if p['churned'] else 'retained'}</b>
        </div>
      </div>
    </div>""", unsafe_allow_html=True)

    ui.kpi_row([
        ui.kpi_card("Avg Balance", f"{p['avg_balance_aed']:,.0f} AED", icon="🏦",
                    delta=f"{p['balance_trend_3m']:+.0%} 3-month trend",
                    delta_up=p['balance_trend_3m'] >= 0, accent="blue",
                    sub="deposit base"),
        ui.kpi_card("Lifetime Value", f"{p['clv_estimate_aed']:,.0f} AED", icon="💎",
                    sub="what leaving would cost the bank", accent="gold"),
        ui.kpi_card("Churn Probability", f"{p['behaviour_score']:.0%}", icon="🎯",
                    sub="calibrated behaviour model",
                    accent={"High": "red", "Medium": "amber", "Low": "green"}[p["risk_tier"]]),
        ui.kpi_card("Friction Signals", f"{int(p['complaints_6m'])} complaints", icon="⚠️",
                    sub=f"{int(p['remittance_count_3m'])} remittances / 3m · "
                        f"intl spike: {'YES' if p['intl_transfer_spike'] else 'no'}",
                    accent="amber"),
    ])

    a, b = st.columns([1.35, 1])
    with a:
        _plot(charts.behaviour_sparkline(p))
    with b:
        seg_avg = cust[cust["segment"] == p["segment"]].mean(numeric_only=True)
        _plot(charts.customer_radar(p, seg_avg))
    _plot(charts.population_position(cust["behaviour_score"], p["behaviour_score"]))
    ui.footer()


# ===========================================================================
# 4 · RISK CENTER (fusion + explainability)
# ===========================================================================
def risk_center():
    j = _journey()
    ui.section("Risk Center", "churn intelligence + the fusion engine, fully explained")
    if not j:
        _need_journey_notice()
        return
    c4 = j["c4"]

    a, b = st.columns([1, 1.25])
    with a:
        _plot(charts.risk_gauge(c4["fused_risk"], c4["risk_tier"]))
        st.markdown(f"""<div class="wafa-card" style="text-align:center">
            {ui.tier_badge(c4['risk_tier'])}
            <div style="color:{C['muted']};font-size:.84rem;margin-top:10px">
              behaviour <b style="color:{C['blue']}">{c4['behaviour_score']:.0%}</b> ·
              text signal <b style="color:{C['purple']}">{c4['text_signal']}</b> ·
              confirmed leaver <b style="color:{C['gold']}">{'yes' if c4['confirmed_leaver'] else 'no'}</b><br>
              CLV protected if saved: <b style="color:{C['gold']}">{c4['clv_estimate_aed']:,.0f} AED</b>
            </div></div>""", unsafe_allow_html=True)
    with b:
        _plot(charts.driver_waterfall(c4["drivers"]))

    ui.section("Fusion Engine", "two independent models, one confidence-weighted decision")
    _plot(charts.fusion_diagram(c4))
    ui.trace_rows([f"⚙️ {t}" for t in c4["fusion_trace"]])
    if c4.get("guard_flags"):
        ui.trace_rows([f"🛡️ {f} — nationality can never influence this score" if "nationality" in f
                       else f"🛡️ {f}" for f in c4["guard_flags"]], "green")

    ui.section("Position vs Portfolio")
    cust = engine.scored_customers()
    _plot(charts.population_position(cust["behaviour_score"], c4["behaviour_score"]))
    ui.footer()


# ===========================================================================
# 5 · DECISION & OUTREACH (+ human review)
# ===========================================================================
def decision_outreach():
    j = _journey()
    ui.section("Decision Engine & LLM Outreach", "transparent rules → guarded draft → human approval")
    if not j:
        _need_journey_notice()
        return
    c4, c5 = j["c4"], j["c5"]
    roi = engine.roi_estimate(c4, c5)

    ui.kpi_row([
        ui.kpi_card("Selected Action", engine.ACTION_LABELS.get(c5["action"], c5["action"]),
                    icon="🎯", sub="chosen by the ordered rules table", accent="gold"),
        ui.kpi_card("Offer Budget", f"{c5['offer_budget_aed']:,.0f} AED", icon="💳",
                    sub="hard-capped by policy · 0 AED enforced for confirmed leavers",
                    accent="blue"),
        ui.kpi_card("Value Protected*", f"{roi['value_protected']:,.0f} AED", icon="🛡️",
                    sub=f"CLV × risk × {roi['uplift']:.0%} assumed uplift", accent="purple"),
        ui.kpi_card("Expected ROI*", "∞" if roi["roi"] == float("inf") else f"{roi['roi']:.1f}×",
                    icon="📈", sub="*uplift assumptions shown transparently — not model output",
                    accent="green"),
    ])

    ui.section("Rules Fired", "every IF-condition evaluated, in order — R1 dignified goodbye is unconditional and first")
    ui.trace_rows([f"⚖️ {t}" for t in c5["rule_trace"]], "gold")

    ui.section("Generated Outreach", "drafter ladder: Qwen2.5-1.5B → 0.5B → FLAN-T5 → deterministic template")
    a, b = st.columns([2.2, 1])
    with b:
        st.markdown("**Channel**")
        st.radio("channel", ["✉️ Email", "📱 SMS", "💬 WhatsApp"], label_visibility="collapsed")
        st.markdown("**Outreach language**")
        new_lang = st.selectbox("lang", ["en", "ar", "hi", "tl"],
                                index=["en", "ar", "hi", "tl"].index(c5["outreach_language"])
                                if c5["outreach_language"] in ["en", "ar", "hi", "tl"] else 0,
                                label_visibility="collapsed")
        if st.button("🔄 Regenerate draft", width="stretch", type="secondary"):
            c5_new = engine.run_m4_stub(c4, j["c2"], outreach_language=new_lang, c1=j["c1"])
            j["c5"] = c5_new
            st.session_state["journey"] = j
            st.rerun()
        meta = c5.get("llm_meta", {})
        st.markdown(f"""<div class="wafa-card" style="font-size:.78rem;color:{C['muted']}">
            model <b style="color:{C['text']}">{meta.get('model','—')}</b><br>
            backend <b style="color:{C['text']}">{meta.get('backend','—')}</b> ·
            quant <b style="color:{C['text']}">{meta.get('quant','—')}</b><br>
            language <b style="color:{C['text']}">{c5['outreach_language']}</b></div>""",
            unsafe_allow_html=True)
    with a:
        ui.draft_panel(c5["draft_text"], rtl=c5["outreach_language"] == "ar")
        if c5.get("guard_flags"):
            ui.trace_rows([f"🛡️ {f}" + (" — template rung is English-only; honest degradation, never silent"
                                        if f == "language_fallback_en" else "")
                           for f in c5["guard_flags"]], "gold")
        else:
            ui.trace_rows(["🛡️ hallucination guard passed — every figure in the draft traces to an approved source fact"], "green")

    ui.section("Human Review — C6", "the pipeline stops here; a person always presses send")
    r1, r2, r3 = st.columns([1, 1, 2])
    notes = r3.text_input("Reviewer notes", placeholder="optional note for the audit trail")
    if r1.button("✅ Approve & Send", width="stretch"):
        engine.record_audit("human_review", j, notes=notes, status="APPROVED")
        st.success("Approved. C6 review record written to the audit trail — outreach released.")
    if r2.button("🚫 Reject Draft", width="stretch", type="secondary"):
        engine.record_audit("human_review", j, notes=notes, status="REJECTED")
        st.error("Rejected. Recorded in the audit trail — nothing was sent.")
    ui.footer()


# ===========================================================================
# 6 · ANALYTICS
# ===========================================================================
def analytics():
    cust = engine.scored_customers()
    msgs = engine.load_messages()
    k = engine.portfolio_kpis()

    ui.section("Executive Analytics", "portfolio-wide intelligence, every number model-scored live")
    ui.kpi_row([
        ui.kpi_card("Revenue Defended*", f"{0.25*k['clv_at_risk']/1e6:.2f}M AED", icon="🛡️",
                    sub="*if 25% of High-tier CLV is retained via outreach", accent="gold"),
        ui.kpi_card("Priority Call List", f"{len(cust[(cust.risk_tier=='High') & (cust.clv_estimate_aed > cust.clv_estimate_aed.quantile(.75))])} customers",
                    icon="📞", sub="High risk × top-quartile CLV — today's outreach queue", accent="red"),
        ui.kpi_card("Dominant Issue", msgs["issue_type"].mode()[0].replace("_", " "), icon="🏷️",
                    sub=f"{(msgs.issue_type == msgs.issue_type.mode()[0]).mean():.0%} of all messages", accent="blue"),
        ui.kpi_card("Non-English Share", f"{(msgs.language != 'en').mean():.0%}", icon="🌐",
                    sub="why multilingual NLP is a hard requirement in the UAE", accent="purple"),
    ])

    a, b = st.columns(2)
    with a:
        _plot(charts.issue_language_heatmap(msgs))
    with b:
        _plot(charts.signal_by_issue(msgs))
    a, b = st.columns([1, 1.1])
    with a:
        _plot(charts.segment_sunburst(cust))
    with b:
        _plot(charts.clv_at_risk_bar(cust))

    ui.section("Top 15 At-Risk Customers", "ranked by churn probability × lifetime value")
    top = (cust.sort_values("clv_at_risk", ascending=False).head(15)
           [["customer_id", "segment", "nationality_region", "tenure_months",
             "behaviour_score", "risk_tier", "clv_estimate_aed", "clv_at_risk"]]
           .rename(columns={"behaviour_score": "churn_prob",
                            "clv_estimate_aed": "clv_aed", "clv_at_risk": "expected_loss_aed"}))
    st.dataframe(
        top, width="stretch", hide_index=True,
        column_config={
            "churn_prob": st.column_config.ProgressColumn(
                "churn probability", format="percent", min_value=0, max_value=1),
            "clv_aed": st.column_config.NumberColumn("CLV (AED)", format="localized"),
            "expected_loss_aed": st.column_config.NumberColumn("expected loss (AED)", format="localized"),
        })
    ui.footer()


# ===========================================================================
# 7 · MODEL PERFORMANCE
# ===========================================================================
def model_performance():
    ie = engine.issue_eval()
    ce = engine.churn_eval()

    ui.section("Model Performance", "computed live on stratified 25% hold-outs — nothing hard-coded")
    st.markdown(f"""<div class="wafa-card" style="font-size:.85rem;color:{C['muted']}">
        ⚠️ <b style="color:{C['warning']}">Honest-evaluation caveat</b> (kept from the project's own
        eval reports): the dataset is synthetic and templated, so near-duplicate wording across the
        split inflates text metrics, and the customers are near-separable on
        <code>balance_trend_3m</code>. Treat these as an upper bound; the per-language parity and
        fairness audits are the parts that transfer.</div>""", unsafe_allow_html=True)

    ui.section("M2 · Issue Classifier — TF-IDF + Logistic Regression")
    ui.kpi_row([
        ui.kpi_card("Hold-out Accuracy", f"{ie['accuracy']:.1%}", icon="🎯",
                    sub=f"n = {ie['n_test']} messages", accent="gold"),
        ui.kpi_card("Macro F1", f"{ie['macro_f1']:.3f}", icon="⚖️",
                    sub="balanced across all 7 issue classes", accent="blue"),
        ui.kpi_card("Macro Precision", f"{ie['macro_precision']:.3f}", icon="🔬", accent="purple",
                    sub="how often a predicted label is right"),
        ui.kpi_card("Macro Recall", f"{ie['macro_recall']:.3f}", icon="🕸️", accent="green",
                    sub="how many true issues we catch"),
    ])
    a, b = st.columns([1.25, 1])
    with a:
        _plot(charts.confusion_heatmap(ie["cm"], ie["labels"]))
    with b:
        _plot(charts.language_parity_bar(ie["by_language"]))
        st.markdown(f"""<div class="wafa-card" style="font-size:.83rem;color:{C['muted']}">
            <b style="color:{C['text']}">Model ladder:</b> TF-IDF+LR is the guaranteed CPU floor.
            The backend auto-upgrades to MiniLM embeddings → DistilmBERT → XLM-R when trained
            artefacts exist — same contract, better multilingual representation.</div>""",
            unsafe_allow_html=True)

    ui.section("M3 · Churn Model — Calibrated Logistic Regression")
    ui.kpi_row([
        ui.kpi_card("ROC AUC", f"{ce['auc']:.3f}", icon="📈",
                    sub=f"hold-out n = {ce['n_test']} customers", accent="gold"),
        ui.kpi_card("Precision / Recall", f"{ce['precision']:.2f} / {ce['recall']:.2f}",
                    icon="⚖️", sub="churner class, threshold 0.5", accent="blue"),
        ui.kpi_card("F1", f"{ce['f1']:.3f}", icon="🧮", accent="purple",
                    sub="harmonic mean"),
        ui.kpi_card("Brier Score", f"{ce['brier']:.4f}", icon="🎯", accent="green",
                    sub="calibration quality — lower is better; enables CLV × probability maths"),
    ])
    a, b = st.columns(2)
    with a:
        _plot(charts.roc_figure(ce["fpr"], ce["tpr"], ce["auc"]))
    with b:
        _plot(charts.calibration_figure(ce["cal_pred"], ce["cal_true"]))
    ui.footer()


# ===========================================================================
# 8 · FAIRNESS & ETHICS
# ===========================================================================
def fairness_ethics():
    fair = engine.fairness_by_region()
    ui.section("Fairness Dashboard", "the professor's explicit requirement — audited live")
    spread = fair["mean_score"].max() - fair["mean_score"].min()
    ui.kpi_row([
        ui.kpi_card("Protected Attribute", "EXCLUDED", icon="🚫",
                    sub="nationality_region is dropped inside the ColumnTransformer — it cannot influence any score",
                    accent="green"),
        ui.kpi_card("Max Score Spread", f"{spread:.3f}", icon="📏",
                    sub="largest gap in mean churn score between regions", accent="blue"),
        ui.kpi_card("Regions Audited", f"{len(fair)}", icon="🌍",
                    sub="demographic-parity style outcome monitoring", accent="purple"),
        ui.kpi_card("Language Parity", "Monitored", icon="🌐",
                    sub="per-language accuracy tracked on Model Performance", accent="gold"),
    ])
    _plot(charts.fairness_region_figure(fair))
    st.markdown(f"""<div class="wafa-card" style="font-size:.88rem;color:{C['muted']}">
        💡 <b style="color:{C['text']}">How to read this:</b> the gold dotted line is the
        <i>actual</i> churn rate per region. Where the blue bars (model score) track the gold line,
        score differences reflect real behavioural differences — not identity. If a region's score
        ever drifted above its true churn rate, that gap would indicate feature leakage (a
        behavioural feature secretly correlating with region) and trigger investigation.</div>""",
        unsafe_allow_html=True)
    st.dataframe(fair.round(3), width="stretch", hide_index=True)

    ui.section("Ethics by Design", "each safeguard is enforced in code, not in a slide")
    ethics = [
        ("🕊️ Dignified Goodbye", "green",
         "Rule R1 fires unconditionally first: a confirmed leaver gets a warm farewell with the offer "
         "budget contract-enforced to 0 AED (validate_c5 raises if violated). No guilt-tripping a family moving home."),
        ("🚫 No Dark Patterns", "blue",
         "The drafter's SYSTEM prompt constrains tone: no urgency manufacturing, no fake scarcity, "
         "no emotional manipulation. Retention through genuine value only."),
        ("👤 Human in the Loop", "purple",
         "Nothing is ever sent autonomously. Every draft requires a C6 review record (approve/reject + "
         "reviewer + timestamp + notes) written to the audit trail."),
        ("🧾 Hallucination Guard", "gold",
         "Every number and date in a generated draft must trace to an approved source fact "
         "(the offer budget, profile fields). Unverifiable figures block the draft."),
        ("⚖️ Structural Fairness", "green",
         "Nationality is excluded from the model architecture itself, then outcomes are still audited "
         "— prevention plus monitoring, not one or the other."),
        ("🔍 Full Transparency", "blue",
         "Every decision ships with its trace: fusion arithmetic, rules fired, model versions, "
         "latency. An auditor can replay any outcome."),
    ]
    for i in range(0, len(ethics), 2):
        cols = st.columns(2)
        for col, (title, color, body) in zip(cols, ethics[i:i+2]):
            col.markdown(f"""<div class="wafa-card">
                <div style="font-weight:800;margin-bottom:6px">{title}</div>
                <div style="font-size:.85rem;color:{C['muted']};line-height:1.65">{body}</div>
                </div>""", unsafe_allow_html=True)
    ui.footer()


# ===========================================================================
# 9 · ARCHITECTURE & AUDIT
# ===========================================================================
def architecture_audit():
    ui.section("System Architecture", "five modules, four frozen contracts, one auditable spine")
    stages = [
        ("M1", "Intake & Language", "script-rule + lexicon LID · English gloss · fastText/NLLB upgrade ladder", "C1", C["blue"]),
        ("M2", "Text Intelligence", "issue classifier · churn-signal · rule NER · departure detector", "C2", C["purple"]),
        ("M3", "Churn & Fusion", "calibrated LR on behaviour · confidence-weighted fusion · drivers · fairness", "C4", C["gold"]),
        ("M4", "Decision & Outreach", "ordered rules table · offer cap · LLM ladder · hallucination guard", "C5", C["success"]),
        ("M5", "Command Center", "this dashboard · human review C6 · audit trail · analytics", "", C["danger"]),
    ]
    cols = st.columns(len(stages))
    for col, (m, name, desc, contract, color) in zip(cols, stages):
        arrow = f'<div style="color:{C["gold"]};font-size:.75rem;margin-top:8px">— {contract} → next</div>' if contract else ""
        col.markdown(f"""<div class="wafa-card" style="min-height:190px;border-top:3px solid {color}">
            <div style="font-weight:900;font-size:1.05rem;color:{color}">{m}</div>
            <div style="font-weight:700;font-size:.9rem;margin:4px 0 8px">{name}</div>
            <div style="font-size:.76rem;color:{C['muted']};line-height:1.6">{desc}</div>{arrow}
            </div>""", unsafe_allow_html=True)
    st.markdown(f"""<div class="wafa-card" style="font-size:.85rem;color:{C['muted']}">
        <b style="color:{C['text']}">Frozen contracts (src/contracts.py):</b> C1 enriched message ·
        C2 text signals · C3 customer profile · C4 risk assessment · C5 outreach decision ·
        C6 human review. Keys can never be renamed or removed; validators fail loudly. Teams
        integrate against contracts, not each other's code — the reason four modules stitched
        cleanly into one platform.</div>""", unsafe_allow_html=True)

    j = _journey()
    if j:
        ui.section("Developer Console", "the last journey, instrumented")
        _plot(charts.latency_bar(j["timings_ms"]))
        with st.expander("🔬 Raw pipeline trace (C1 → C5 JSON)"):
            st.json({k: j[k] for k in ["c1", "c2", "c4", "c5"]})

    ui.section("Audit Trail", "every AI decision + every human review this session")
    log = engine.audit_log()
    if not log:
        st.markdown(f'<div class="wafa-card" style="color:{C["muted"]}">No events yet — run an '
                    'analysis and approve/reject a draft to populate the trail.</div>',
                    unsafe_allow_html=True)
    else:
        df = pd.DataFrame(log)
        df["model_versions"] = df["model_versions"].apply(json.dumps)
        st.dataframe(df.iloc[::-1], width="stretch", hide_index=True)
        st.download_button("⬇️ Export audit log (JSONL)",
                           "\n".join(json.dumps(r) for r in log),
                           file_name="wafa_audit_log.jsonl", mime="application/jsonl")
    ui.footer()
