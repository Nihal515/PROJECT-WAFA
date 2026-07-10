"""Project Wafa — reusable HTML components (flashcards, chips, hero, status)."""
from __future__ import annotations

import time
from typing import Any, Dict, List, Optional

import streamlit as st

from .theme import C

_ACCENTS = {"gold": C["gold"], "blue": C["blue"], "purple": C["purple"],
            "green": C["success"], "red": C["danger"], "amber": C["warning"]}


def kpi_card(label: str, value: str, sub: str = "", accent: str = "gold",
             icon: str = "", delta: Optional[str] = None, delta_up: bool = True) -> str:
    acc = _ACCENTS.get(accent, C["gold"])
    delta_html = ""
    if delta:
        cls = "delta-up" if delta_up else "delta-dn"
        arrow = "▲" if delta_up else "▼"
        delta_html = f'<span class="{cls}">{arrow} {delta}</span> · '
    return f"""
    <div class="wafa-card kpi" style="--acc:{acc}">
      <div class="accent"></div>
      <div class="label">{icon} {label}</div>
      <div class="value">{value}</div>
      <div class="sub">{delta_html}{sub}</div>
    </div>"""


def kpi_row(cards: List[str]) -> None:
    cols = st.columns(len(cards))
    for col, html in zip(cols, cards):
        col.markdown(html, unsafe_allow_html=True)


def section(title: str, desc: str = "") -> None:
    st.markdown(
        f'<div class="sec"><div class="bar"></div><div class="t">{title}</div>'
        f'<div class="d">{desc}</div></div>', unsafe_allow_html=True)


def hero() -> None:
    st.markdown("""
    <div class="hero">
      <div class="title">WAFA</div>
      <div class="ar">وفاء</div>
      <div class="subtitle">Customer Retention Intelligence Platform</div>
      <div class="bank">🦅 Falcon Bank · United Arab Emirates</div>
    </div>""", unsafe_allow_html=True)


def status_bar(latency_ms: Optional[float] = None) -> None:
    lat = f"{latency_ms:,.0f} ms" if latency_ms else "—"
    st.markdown(f"""
    <div class="statusbar">
      <span class="statuspill"><span class="dot"></span> Language ID <b>online</b></span>
      <span class="statuspill"><span class="dot"></span> Issue Classifier <b>tfidf-lr-v1</b></span>
      <span class="statuspill"><span class="dot"></span> NER <b>online</b></span>
      <span class="statuspill"><span class="dot"></span> Churn Model <b>calibrated-v1</b></span>
      <span class="statuspill"><span class="dot amber"></span> LLM <b>template ladder</b></span>
      <span class="statuspill">⚡ Last inference <b>{lat}</b></span>
      <span class="statuspill">🖥 Runtime <b>CPU · Streamlit Cloud</b></span>
    </div>""", unsafe_allow_html=True)


def tier_badge(tier: str) -> str:
    return f'<span class="tier {tier}">{tier} RISK</span>'


def chips(items: List[str], color: str) -> str:
    return "".join(f'<span class="chip {color}">{i}</span>' for i in items)


def entity_chips(entities: Dict[str, List[Any]]) -> None:
    palette = {"products": ("💼", "blue"), "amounts_aed": ("💰", "gold"),
               "destinations": ("🌍", "purple"), "dates": ("📅", "green")}
    any_found = False
    html = ""
    for key, (icon, color) in palette.items():
        for val in entities.get(key, []):
            any_found = True
            label = f"{val:,.0f} AED" if key == "amounts_aed" and isinstance(val, (int, float)) else str(val)
            html += f'<span class="chip {color}">{icon} {key.replace("_aed","").replace("_"," ").title()[:-1] if key.endswith("s") else key} · <b>{label}</b></span>'
    if not any_found:
        html = f'<span style="color:{C["muted"]};font-size:.88rem">No structured entities detected in this message.</span>'
    st.markdown(f'<div class="wafa-card">{html}</div>', unsafe_allow_html=True)


def trace_rows(rows: List[str], flavor: str = "") -> None:
    for r in rows:
        st.markdown(f'<div class="trace {flavor}">{r}</div>', unsafe_allow_html=True)


def draft_panel(text: str, rtl: bool = False) -> None:
    direction = 'dir="rtl" style="text-align:right;font-family:\'IBM Plex Sans Arabic\',sans-serif"' if rtl else ""
    st.markdown(f'<div class="draft" {direction}>{text}</div>', unsafe_allow_html=True)


def message_panel(text: str, rtl: bool = False) -> None:
    direction = 'dir="rtl" style="text-align:right;font-family:\'IBM Plex Sans Arabic\',sans-serif"' if rtl else ""
    st.markdown(f'<div class="msgbox" {direction}>{text}</div>', unsafe_allow_html=True)


def thinking_animation(timings: Dict[str, float]) -> None:
    """The AI-thinking sequence. Stage labels animate in order and each stage
    shows its GENUINE measured latency once 'complete'."""
    stages = [
        ("🌐", "Detecting language & building English gloss", "M1 · Intake & Language"),
        ("🧠", "Classifying issue · scoring churn signal · extracting entities", "M2 · Text Intelligence"),
        ("📈", "Loading customer profile · running calibrated churn model · fusing scores", "M3 · Churn & Fusion"),
        ("✍️", "Firing decision rules · drafting outreach · hallucination guard", "M4 · Decision & Outreach"),
        ("👤", "Routing to human review — nothing sends without approval", None),
    ]
    holder = st.empty()
    done: List[str] = []
    for icon, label, key in stages:
        lines = "".join(done)
        holder.markdown(
            f'<div class="wafa-card">{lines}'
            f'<div style="color:{C["gold"]};font-weight:600;padding:4px 0">'
            f'{icon} {label}<span style="opacity:.6"> …</span></div></div>',
            unsafe_allow_html=True)
        time.sleep(0.45)
        ms = f' <span style="color:{C["muted"]};font-size:.78rem">({timings[key]:,.1f} ms)</span>' if key else ""
        done.append(
            f'<div style="color:{C["success"]};padding:4px 0">✓ {label}{ms}</div>')
    holder.markdown(f'<div class="wafa-card">{"".join(done)}</div>',
                    unsafe_allow_html=True)
    time.sleep(0.3)
    holder.empty()


def footer() -> None:
    st.markdown("""
    <div class="wafa-footer">
      <b>PROJECT WAFA · وفاء</b> — Enterprise AI Customer Retention Intelligence · Falcon Bank UAE<br>
      Pipeline: M1 Intake → M2 Text Intelligence → M3 Churn Fusion → M4 Decision &amp; Outreach → M5 Command Center<br>
      Built with Python · scikit-learn · Calibrated Logistic Regression · TF-IDF · Rules Engine ·
      Template/Qwen LLM Ladder · Streamlit · Plotly
    </div>""", unsafe_allow_html=True)


def sidebar_brand() -> None:
    st.sidebar.markdown("""
    <div class="brand">
      <div class="logo">🦅</div>
      <div class="name">PROJECT WAFA</div>
      <div class="ar">وفاء</div>
      <div class="sub">Falcon Bank · Retention AI</div>
    </div><hr style="margin:8px 0 4px">""", unsafe_allow_html=True)
