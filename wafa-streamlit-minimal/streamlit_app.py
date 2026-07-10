"""
PROJECT WAFA · وفاء — Enterprise AI Customer Retention Intelligence Platform
Falcon Bank UAE · M5 Command Center

Streamlit Cloud entry point. Presentation layer only: every prediction comes
from the real M1→M2→M3→M4 pipeline in ``src/`` (see app/engine.py).

Run locally:   streamlit run streamlit_app.py
"""
import os
import sys
from pathlib import Path

# Make the repo importable regardless of Streamlit Cloud's working directory,
# and force the deterministic (no-torch) drafter before any src import.
sys.path.insert(0, str(Path(__file__).resolve().parent))
os.environ.setdefault("WAFA_LLM", "template")

import streamlit as st

st.set_page_config(
    page_title="Project Wafa · Falcon Bank",
    page_icon="🦅",
    layout="wide",
    initial_sidebar_state="expanded",
)

from app import theme, views
from app.components import sidebar_brand
from app.theme import C

theme.inject()
sidebar_brand()

PAGES = {
    "🏠  Command Center": views.command_center,
    "🤖  AI Analysis": views.ai_analysis,
    "👤  Customer 360": views.customer_360,
    "🎯  Risk Center": views.risk_center,
    "✉️  Decision & Outreach": views.decision_outreach,
    "📊  Analytics": views.analytics,
    "🧪  Model Performance": views.model_performance,
    "🛡️  Fairness & Ethics": views.fairness_ethics,
    "🏗️  Architecture & Audit": views.architecture_audit,
}

choice = st.sidebar.radio("Navigation", list(PAGES.keys()),
                          label_visibility="collapsed")

st.sidebar.markdown(f"""
<hr style="margin:10px 0">
<div style="font-size:.72rem;color:{C['muted']};line-height:2;padding:0 6px">
  <span style="color:{C['success']}">●</span> All models online · CPU<br>
  <span style="color:{C['gold']}">●</span> Human-in-the-loop enforced<br>
  <span style="color:{C['blue']}">●</span> Audit trail active
</div>
<div style="font-size:.66rem;color:{C['muted']};padding:14px 6px 0;letter-spacing:.08em">
  PROJECT WAFA v1.0<br>M1→M2→M3→M4→M5 · integrated
</div>
""", unsafe_allow_html=True)

PAGES[choice]()
