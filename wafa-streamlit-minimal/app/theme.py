"""Project Wafa — global visual system.

Dark, glassmorphic, enterprise-banking aesthetic. Injected once per page run.
Palette and typography follow the design brief exactly:
  bg #09090B · card #111315 · card-2 #17191D · gold #E6B214 · blue #4F9DFF
  purple #8B5CF6 · success #00C853 · danger #FF5252 · warning #FFB300
"""
import streamlit as st

# Single source of truth for colours (used by charts.py too).
C = {
    "bg": "#09090B",
    "card": "#111315",
    "card2": "#17191D",
    "gold": "#E6B214",
    "blue": "#4F9DFF",
    "purple": "#8B5CF6",
    "success": "#00C853",
    "danger": "#FF5252",
    "warning": "#FFB300",
    "text": "#FFFFFF",
    "muted": "#A8B0B9",
    "border": "rgba(255,255,255,0.08)",
}

_CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800;900&family=IBM+Plex+Sans+Arabic:wght@400;600;700&display=swap');

html, body, [class*="css"], .stApp, p, span, div, label, input, textarea {{
    font-family: 'Inter', 'SF Pro Display', 'IBM Plex Sans', sans-serif;
}}
.stApp {{ background: {C['bg']}; }}
.stApp::before {{
    content:""; position:fixed; inset:0; pointer-events:none; z-index:0;
    background:
      radial-gradient(900px 500px at 85% -10%, rgba(79,157,255,.07), transparent 60%),
      radial-gradient(800px 500px at -10% 110%, rgba(230,178,20,.05), transparent 60%),
      radial-gradient(600px 400px at 50% 120%, rgba(139,92,246,.05), transparent 60%);
}}
.block-container {{ padding-top: 1.2rem; padding-bottom: 3rem; max-width: 1450px; }}
#MainMenu, footer, header[data-testid="stHeader"] {{ visibility: hidden; height: 0; }}

/* ---------- keyframes ---------- */
@keyframes fadeUp   {{ from {{opacity:0; transform:translateY(14px);}} to {{opacity:1; transform:none;}} }}
@keyframes pulse    {{ 0%,100% {{opacity:1; box-shadow:0 0 0 0 rgba(0,200,83,.55);}} 50% {{opacity:.75; box-shadow:0 0 0 6px rgba(0,200,83,0);}} }}
@keyframes gradmove {{ 0% {{background-position:0% 50%;}} 50% {{background-position:100% 50%;}} 100% {{background-position:0% 50%;}} }}
@keyframes shimmer  {{ 0% {{background-position:-400px 0;}} 100% {{background-position:400px 0;}} }}
@keyframes floaty   {{ 0%,100% {{transform:translateY(0);}} 50% {{transform:translateY(-5px);}} }}

/* ---------- glass card ---------- */
.wafa-card {{
    background: linear-gradient(150deg, {C['card']} 0%, {C['card2']} 100%);
    border: 1px solid {C['border']};
    border-radius: 18px;
    padding: 20px 22px;
    backdrop-filter: blur(14px);
    box-shadow: 0 10px 34px rgba(0,0,0,.45), inset 0 1px 0 rgba(255,255,255,.04);
    animation: fadeUp .5s ease both;
    transition: transform .22s ease, border-color .22s ease, box-shadow .22s ease;
    position: relative; overflow: hidden;
}}
.wafa-card:hover {{
    transform: translateY(-3px);
    border-color: rgba(230,178,20,.35);
    box-shadow: 0 18px 44px rgba(0,0,0,.6), 0 0 0 1px rgba(230,178,20,.12);
}}

/* ---------- KPI flashcard ---------- */
.kpi {{ min-height: 118px; }}
.kpi .accent {{ position:absolute; top:0; left:0; right:0; height:3px;
    background: linear-gradient(90deg, var(--acc,#E6B214), transparent 80%); }}
.kpi .label {{ font-size:.72rem; letter-spacing:.12em; text-transform:uppercase;
    color:{C['muted']}; font-weight:600; margin-bottom:8px; display:flex; gap:7px; align-items:center; }}
.kpi .value {{ font-size:2.05rem; font-weight:800; line-height:1.08; color:{C['text']};
    font-variant-numeric: tabular-nums; letter-spacing:-.02em; }}
.kpi .sub {{ font-size:.8rem; color:{C['muted']}; margin-top:7px; }}
.kpi .delta-up {{ color:{C['success']}; font-weight:700; }}
.kpi .delta-dn {{ color:{C['danger']}; font-weight:700; }}

/* ---------- hero ---------- */
.hero {{ text-align:center; padding: 38px 10px 26px; animation: fadeUp .6s ease both; }}
.hero .title {{
    font-size: 4.4rem; font-weight: 900; letter-spacing:-.03em; line-height:1;
    background: linear-gradient(90deg, {C['gold']}, #fff 40%, {C['blue']} 70%, {C['purple']});
    background-size: 300% 100%;
    -webkit-background-clip: text; background-clip: text; color: transparent;
    animation: gradmove 9s ease infinite;
}}
.hero .ar {{
    font-family:'IBM Plex Sans Arabic', sans-serif; font-size: 2.3rem; font-weight:700;
    color:{C['gold']}; margin-top:-6px; opacity:.95; animation: floaty 6s ease-in-out infinite;
}}
.hero .subtitle {{ color:{C['muted']}; font-size:1.02rem; letter-spacing:.24em;
    text-transform:uppercase; margin-top:14px; font-weight:500; }}
.hero .bank {{ color:{C['gold']}; font-weight:700; letter-spacing:.14em; font-size:.85rem;
    text-transform:uppercase; margin-top:6px; }}

/* ---------- live status ribbon ---------- */
.statusbar {{ display:flex; flex-wrap:wrap; gap:10px; justify-content:center;
    padding: 6px 0 4px; animation: fadeUp .7s ease both; }}
.statuspill {{
    display:inline-flex; align-items:center; gap:8px;
    background:{C['card']}; border:1px solid {C['border']}; border-radius:999px;
    padding: 6px 14px; font-size:.74rem; color:{C['muted']}; font-weight:600;
    letter-spacing:.04em;
}}
.dot {{ width:8px; height:8px; border-radius:50%; background:{C['success']}; animation:pulse 2.2s infinite; }}
.dot.amber {{ background:{C['warning']}; box-shadow:none; animation:none; }}
.statuspill b {{ color:{C['text']}; font-weight:700; }}

/* ---------- section header ---------- */
.sec {{ display:flex; align-items:baseline; gap:12px; margin: 26px 0 12px; animation: fadeUp .5s ease both; }}
.sec .t {{ font-size:1.28rem; font-weight:800; letter-spacing:-.01em; color:{C['text']}; }}
.sec .d {{ font-size:.82rem; color:{C['muted']}; }}
.sec .bar {{ width:26px; height:4px; border-radius:4px;
    background:linear-gradient(90deg,{C['gold']},{C['blue']}); align-self:center; }}

/* ---------- entity chips ---------- */
.chip {{ display:inline-flex; align-items:center; gap:7px; margin:4px 6px 4px 0;
    padding:6px 13px; border-radius:999px; font-size:.8rem; font-weight:600;
    border:1px solid; }}
.chip.gold   {{ color:{C['gold']};    border-color:rgba(230,178,20,.4);  background:rgba(230,178,20,.08); }}
.chip.blue   {{ color:{C['blue']};    border-color:rgba(79,157,255,.4);  background:rgba(79,157,255,.08); }}
.chip.purple {{ color:{C['purple']};  border-color:rgba(139,92,246,.4);  background:rgba(139,92,246,.08); }}
.chip.green  {{ color:{C['success']}; border-color:rgba(0,200,83,.4);    background:rgba(0,200,83,.08); }}
.chip.red    {{ color:{C['danger']};  border-color:rgba(255,82,82,.4);   background:rgba(255,82,82,.08); }}
.chip.amber  {{ color:{C['warning']}; border-color:rgba(255,179,0,.4);   background:rgba(255,179,0,.08); }}

/* ---------- risk tier badges ---------- */
.tier {{ display:inline-block; padding:5px 16px; border-radius:999px; font-weight:800;
    font-size:.82rem; letter-spacing:.06em; text-transform:uppercase; }}
.tier.High   {{ background:rgba(255,82,82,.14); color:{C['danger']};  border:1px solid rgba(255,82,82,.45); }}
.tier.Medium {{ background:rgba(255,179,0,.13); color:{C['warning']}; border:1px solid rgba(255,179,0,.45); }}
.tier.Low    {{ background:rgba(0,200,83,.12);  color:{C['success']}; border:1px solid rgba(0,200,83,.45); }}

/* ---------- pipeline trace / rule rows ---------- */
.trace {{ font-family:'SF Mono', ui-monospace, Menlo, monospace; font-size:.8rem;
    color:{C['muted']}; background:{C['card2']}; border:1px solid {C['border']};
    border-left:3px solid {C['blue']}; border-radius:10px; padding:10px 14px; margin:6px 0; }}
.trace.gold {{ border-left-color:{C['gold']}; }}
.trace.green {{ border-left-color:{C['success']}; }}

/* ---------- draft / message panels ---------- */
.draft {{ background:linear-gradient(150deg,{C['card']},{C['card2']});
    border:1px solid rgba(139,92,246,.3); border-radius:16px; padding:22px 24px;
    font-size:.96rem; line-height:1.75; color:#E9ECEF; animation:fadeUp .5s ease both;
    box-shadow:0 10px 30px rgba(139,92,246,.08); }}
.msgbox {{ background:{C['card2']}; border:1px solid {C['border']}; border-radius:14px;
    padding:16px 18px; line-height:1.7; color:#DDE1E6; font-size:.93rem; }}

/* ---------- footer ---------- */
.wafa-footer {{ text-align:center; color:{C['muted']}; font-size:.76rem; margin-top:46px;
    padding-top:18px; border-top:1px solid {C['border']}; letter-spacing:.05em; line-height:2; }}
.wafa-footer b {{ color:{C['gold']}; }}

/* ---------- streamlit widget restyle ---------- */
.stTabs [data-baseweb="tab-list"] {{ gap:4px; background:{C['card']}; padding:5px;
    border-radius:12px; border:1px solid {C['border']}; }}
.stTabs [data-baseweb="tab"] {{ border-radius:9px; padding:7px 16px; color:{C['muted']};
    font-weight:600; font-size:.86rem; }}
.stTabs [aria-selected="true"] {{ background:linear-gradient(135deg, rgba(230,178,20,.16), rgba(79,157,255,.12)) !important;
    color:{C['text']} !important; }}
.stButton>button {{
    background:linear-gradient(135deg,{C['gold']},#c99a0e); color:#0b0b0d; font-weight:800;
    border:none; border-radius:11px; padding:.55rem 1.3rem; letter-spacing:.02em;
    transition:all .18s ease; }}
.stButton>button:hover {{ transform:translateY(-1px); box-shadow:0 8px 22px rgba(230,178,20,.35); color:#000; }}
.stButton>button[kind="secondary"] {{ background:{C['card2']}; color:{C['text']};
    border:1px solid {C['border']}; font-weight:600; }}
div[data-testid="stTextArea"] textarea {{ background:{C['card2']}; border:1px solid {C['border']};
    border-radius:12px; color:{C['text']}; font-size:.95rem; }}
div[data-baseweb="select"]>div {{ background:{C['card2']}; border-color:{C['border']}; border-radius:10px; }}
[data-testid="stSidebar"] {{ background:linear-gradient(180deg,#0B0C0E, #0e1013);
    border-right:1px solid {C['border']}; }}
[data-testid="stSidebar"] .stRadio label {{ color:{C['muted']}; }}
[data-testid="stMetric"] {{ background:{C['card']}; border:1px solid {C['border']};
    border-radius:14px; padding:14px 16px; }}
div[data-testid="stExpander"] {{ background:{C['card']}; border:1px solid {C['border']}; border-radius:14px; }}
[data-testid="stDataFrame"] {{ border:1px solid {C['border']}; border-radius:12px; }}
hr {{ border-color:{C['border']}; }}

/* sidebar brand */
.brand {{ text-align:center; padding: 14px 0 6px; }}
.brand .logo {{ font-size:2.1rem; }}
.brand .name {{ font-weight:900; font-size:1.22rem; letter-spacing:.02em;
    background:linear-gradient(90deg,{C['gold']},{C['blue']});
    -webkit-background-clip:text; background-clip:text; color:transparent; }}
.brand .ar {{ font-family:'IBM Plex Sans Arabic',sans-serif; color:{C['gold']}; font-size:1rem; }}
.brand .sub {{ color:{C['muted']}; font-size:.66rem; letter-spacing:.2em; text-transform:uppercase; margin-top:3px; }}
</style>
"""


def inject() -> None:
    """Inject the global stylesheet (idempotent per rerun)."""
    st.markdown(_CSS, unsafe_allow_html=True)
