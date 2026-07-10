"""
Central configuration for Project Wafa (M2/M3).

Everything tunable lives here so behaviour is auditable and reproducible:
paths, the global random seed, model-backend selection + fallback ladder,
and all decision thresholds referenced by guardrails and fusion.
"""
from __future__ import annotations

import os
from pathlib import Path

# ---------------------------------------------------------------------------
# Paths (repo-root anchored; container bind-mounts the repo at /work)
# ---------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
MODELS_DIR = ROOT / "models"
M2_MODELS_DIR = MODELS_DIR / "m2"
M3_MODELS_DIR = MODELS_DIR / "m3"
EVAL_DIR = ROOT / "eval"
M2_EVAL_DIR = EVAL_DIR / "m2"
M3_EVAL_DIR = EVAL_DIR / "m3"
INTEGRATION_EVAL_DIR = EVAL_DIR / "integration"
FIXTURES_DIR = ROOT / "fixtures"
REPORTS_DIR = ROOT / "reports"

MESSAGES_CSV = DATA_DIR / "messages.csv"
CUSTOMERS_CSV = DATA_DIR / "customers.csv"

# ---------------------------------------------------------------------------
# Reproducibility
# ---------------------------------------------------------------------------
RANDOM_SEED = 42
TEST_SIZE = 0.25  # held-out fraction for M2/M3 evaluation

# ---------------------------------------------------------------------------
# M2 model backend selection
# ---------------------------------------------------------------------------
# Requested backend (override via env WAFA_M2_BACKEND). The pipeline resolves
# this against what is ACTUALLY available on disk/importable and falls back
# down the ladder without ever raising at inference time.
M2_MODEL_BACKEND = os.environ.get("WAFA_M2_BACKEND", "tfidf_lr")

# Fallback ladder: strongest -> most reliable. run_m2 walks DOWN from the
# requested backend until it finds one that loads AND predicts.
# xlmr (Level 4) sits at the top; tfidf_lr is always the floor.
M2_BACKEND_LADDER = ["xlmr", "distilmbert", "minilm_lr", "tfidf_lr"]

# Model artefact filenames (under models/m2/)
M2_TFIDF_ISSUE = "issue_tfidf_lr.joblib"
M2_TFIDF_SIGNAL = "signal_tfidf_lr.joblib"
M2_MINILM_ISSUE = "issue_minilm_lr.joblib"
M2_MINILM_SIGNAL = "signal_minilm_lr.joblib"
M2_MINILM_EMBEDDER = "minilm_embedder_name.txt"
M2_DISTILMBERT_ISSUE_DIR = "distilmbert_issue"
M2_DISTILMBERT_SIGNAL_DIR = "distilmbert_signal"
M2_XLMR_ISSUE_DIR = "xlmr_issue"
M2_XLMR_SIGNAL_DIR = "xlmr_signal"

MINILM_MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
DISTILMBERT_MODEL_NAME = "distilbert-base-multilingual-cased"
XLMR_MODEL_NAME = "xlm-roberta-base"

# ---------------------------------------------------------------------------
# M2 guardrail thresholds
# ---------------------------------------------------------------------------
LOW_ISSUE_CONF = 0.60
LOW_SIGNAL_CONF = 0.60
LOW_LANG_CONF = 0.60

# Issue types that normally carry entities (used for entity_extraction_empty).
ISSUE_TYPES_EXPECTING_ENTITIES = {
    "Remittance_Transfer",
    "Fees_Charges",
    "Loan_Mortgage",
    "Card_Services",
}

# ---------------------------------------------------------------------------
# M3 churn model features
# ---------------------------------------------------------------------------
NUMERIC_FEATURES = [
    "tenure_months",
    "products_held",
    "avg_balance_aed",
    "balance_trend_3m",
    "remittance_count_3m",
    "complaints_6m",
    "branch_visits_trend",
]
BOOLEAN_FEATURES = [
    "salary_credit_active",
    "intl_transfer_spike",
]
CATEGORICAL_FEATURES = [
    "segment",
]
# Explicitly excluded from the model. nationality_region is fairness-audit only.
EXCLUDED_FROM_MODEL = ["nationality_region", "customer_id", "churned"]
TARGET = "churned"

M3_MODEL_FILE = "churn_lr.joblib"
M3_CALIBRATED_MODEL_FILE = "churn_lr_calibrated.joblib"

# ---------------------------------------------------------------------------
# M3 fusion + risk thresholds  (see fusion.py; kept here for auditability)
# ---------------------------------------------------------------------------
SIGNAL_MAP = {"High": 0.90, "Medium": 0.50, "Low": 0.10}
BASE_TEXT_WEIGHT = 0.45
LOW_SIGNAL_CONF_TEXT_WEIGHT = 0.25  # text weight when signal_confidence < LOW_SIGNAL_CONF
RISK_TIER_HIGH = 0.70
RISK_TIER_MEDIUM = 0.40
FAIRNESS_HIGH_RISK_THRESHOLD = 0.70

# Flags a High fused risk that leans on low-confidence text.
HIGH_RISK_LOW_CONF_TEXT_SIGNAL_CONF = 0.60


def ensure_dirs() -> None:
    """Create output dirs if missing (safe to call repeatedly)."""
    for d in (
        MODELS_DIR, M2_MODELS_DIR, M3_MODELS_DIR, EVAL_DIR, M2_EVAL_DIR,
        M3_EVAL_DIR, INTEGRATION_EVAL_DIR, FIXTURES_DIR, REPORTS_DIR,
    ):
        d.mkdir(parents=True, exist_ok=True)
