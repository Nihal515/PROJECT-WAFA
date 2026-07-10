"""M2 model-backend loading + the fallback ladder (never fails at inference).

Ladder (config.M2_BACKEND_LADDER): xlmr -> distilmbert -> minilm_lr -> tfidf_lr.
``resolve_backend`` walks DOWN from the requested backend until one both loads
and predicts; TF-IDF+LR is the guaranteed floor (tiny joblib, no downloads).
Each loaded backend exposes:

    predict(text) -> (issue_type, issue_conf, churn_signal, signal_conf)
"""
from __future__ import annotations

from pathlib import Path
from typing import Optional, Tuple

from .. import config


class _SklearnJoblibBackend:
    """TF-IDF+LR or MiniLM+LR heads persisted as sklearn pipelines (joblib)."""

    def __init__(self, name: str, issue_path: Path, signal_path: Path):
        import joblib

        self.name = name
        self._issue = joblib.load(issue_path)
        self._signal = joblib.load(signal_path)

    def _one(self, model, text: str) -> Tuple[str, float]:
        proba = model.predict_proba([text])[0]
        idx = int(proba.argmax())
        return str(model.classes_[idx]), float(proba[idx])

    def predict(self, text: str):
        issue, ic = self._one(self._issue, text)
        signal, sc = self._one(self._signal, text)
        return issue, ic, signal, sc


class _TransformerBackend:
    """Fine-tuned DistilmBERT / XLM-R heads saved with ``save_pretrained``."""

    def __init__(self, name: str, issue_dir: Path, signal_dir: Path):
        import torch  # noqa: F401 — fail fast if torch is absent
        from transformers import (AutoModelForSequenceClassification,
                                  AutoTokenizer)

        self.name = name
        self._parts = {}
        for task, d in (("issue", issue_dir), ("signal", signal_dir)):
            tok = AutoTokenizer.from_pretrained(str(d))
            mdl = AutoModelForSequenceClassification.from_pretrained(str(d))
            mdl.eval()
            self._parts[task] = (tok, mdl)

    def _one(self, task: str, text: str) -> Tuple[str, float]:
        import torch

        tok, mdl = self._parts[task]
        with torch.no_grad():
            enc = tok(text, return_tensors="pt", truncation=True, max_length=128)
            probs = mdl(**enc).logits.softmax(-1)[0]
        idx = int(probs.argmax())
        return str(mdl.config.id2label[idx]), float(probs[idx])

    def predict(self, text: str):
        issue, ic = self._one("issue", text)
        signal, sc = self._one("signal", text)
        return issue, ic, signal, sc


def _try_load(backend: str):
    m = config.M2_MODELS_DIR
    if backend == "tfidf_lr":
        return _SklearnJoblibBackend(
            "tfidf_lr", m / config.M2_TFIDF_ISSUE, m / config.M2_TFIDF_SIGNAL)
    if backend == "minilm_lr":
        return _SklearnJoblibBackend(
            "minilm_lr", m / config.M2_MINILM_ISSUE, m / config.M2_MINILM_SIGNAL)
    if backend == "distilmbert":
        return _TransformerBackend(
            "distilmbert", m / config.M2_DISTILMBERT_ISSUE_DIR,
            m / config.M2_DISTILMBERT_SIGNAL_DIR)
    if backend == "xlmr":
        return _TransformerBackend(
            "xlmr", m / config.M2_XLMR_ISSUE_DIR, m / config.M2_XLMR_SIGNAL_DIR)
    raise ValueError(f"unknown M2 backend {backend!r}")


_CACHE: dict = {}


def resolve_backend(requested: Optional[str] = None):
    """Return the strongest loadable backend at or below ``requested``.

    Never raises for a missing/broken backend — walks down the ladder. Only
    raises if even the TF-IDF floor is absent (train_baseline not run yet).
    """
    requested = requested or config.M2_MODEL_BACKEND
    ladder = config.M2_BACKEND_LADDER
    start = ladder.index(requested) if requested in ladder else len(ladder) - 1
    errors = []
    for backend in ladder[start:]:
        if backend in _CACHE:
            return _CACHE[backend]
        try:
            loaded = _try_load(backend)
            loaded.predict("smoke test message")  # must load AND predict
            _CACHE[backend] = loaded
            return loaded
        except Exception as exc:  # missing artefact / heavy import failure
            errors.append(f"{backend}: {type(exc).__name__}: {exc}")
    raise RuntimeError(
        "No M2 backend available — run `python -m src.m2_text_intel.train_baseline` "
        "to create the TF-IDF floor. Tried:\n  " + "\n  ".join(errors))


__all__ = ["resolve_backend"]
