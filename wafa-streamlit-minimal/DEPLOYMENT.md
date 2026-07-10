# 🦅 Project Wafa — Deploy to Streamlit Cloud (GitHub)

The dashboard entry point is **`streamlit_app.py`** at the repo root. It runs the
REAL M1→M2→M3→M4 pipeline in `src/` fully offline on CPU — no GPU, no model
downloads, no secrets needed.

## 1 · Run locally first (optional sanity check)

```bash
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run streamlit_app.py
```

## 2 · Push to GitHub

```bash
git init
git add .
git commit -m "Project Wafa — M5 enterprise dashboard"
git branch -M main
git remote add origin https://github.com/<your-username>/project-wafa.git
git push -u origin main
```

> ✅ Do NOT delete `models/` or `data/` — the shipped `*.joblib` artefacts and
> CSVs are what the dashboard scores with. They are small (<1 MB total) and
> `.gitignore` already keeps only the light ones.

## 3 · Deploy on Streamlit Community Cloud

1. Go to **share.streamlit.io** → **New app**.
2. Repository: `your-username/project-wafa` · Branch: `main`.
3. Main file path: `streamlit_app.py`.
4. Advanced settings → Python version: **3.12** (3.11–3.13 all work).
5. Click **Deploy**. First build takes ~2–3 minutes.

That's it. `requirements.txt` is deliberately minimal, and `scikit-learn` is
**pinned to 1.7.2** — the exact version the model artefacts were trained with —
so unpickling is clean and predictions are bit-identical in the cloud.

## 4 · Demoing to the professor

Open **🤖 AI Analysis** and use the four one-click **Professor Demo Mode**
scenarios. Each exercises a different branch of the decision engine:

| Scenario | Pipeline outcome shown |
|---|---|
| 🔴 High-Risk · Arabic | `ar` detected → Fees_Charges → High tier → **R2 fee_waiver (500 AED)** |
| ✈️ Genuine UAE Leaver | explicit-departure flag → confirmed leaver → **R1 dignified_goodbye (budget forced to 0)** |
| 💳 High-Risk · Hindi | `hi` detected → Card_Services → High tier → **R3 rm_call** |
| 🟢 Routine Low-Risk | General_Query → Low tier → **R7 standard_service** |

Then walk: **Risk Center** (gauge + driver waterfall + fusion trace) →
**Decision & Outreach** (rules fired, ROI, draft, Approve) →
**Architecture & Audit** (measured latencies + the audit record you just created) →
**Model Performance** & **Fairness & Ethics** (live-computed hold-out metrics,
language parity, region audit).

## Troubleshooting

| Symptom | Fix |
|---|---|
| `InconsistentVersionWarning` on sklearn | You unpinned scikit-learn. Restore `scikit-learn==1.7.2`, or retrain locally: `python -m src.m2_text_intel.train_baseline && python -m src.m3_churn_fusion.train_churn` and push the new joblibs. |
| `ModuleNotFoundError: src` | Main file path must be `streamlit_app.py` at the repo **root** (it inserts the repo into `sys.path`). |
| App sleeps after inactivity | Normal on the free tier — it wakes on the next visit. Open it 5 minutes before the presentation. |
