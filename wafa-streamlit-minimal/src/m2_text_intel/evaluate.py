"""Evaluate the M2 baseline honestly: stratified split + per-language breakdown.

The dataset is synthetic/templated, so headline numbers are inflated; we report
that caveat in the artefact. Writes eval/m2/m2_metrics.md.

Run:  python -m src.m2_text_intel.evaluate
"""
from __future__ import annotations

from sklearn.metrics import (accuracy_score, classification_report,
                             confusion_matrix, f1_score)
from sklearn.model_selection import train_test_split

from .. import config
from ..utils.io import load_messages
from .train_baseline import build_model


def _fit_eval(df, label_col: str, lines: list) -> None:
    X = df["text"].astype(str)
    y = df[label_col].astype(str)
    Xtr, Xte, ytr, yte, _, lang_te = train_test_split(
        X, y, df["language"], test_size=config.TEST_SIZE,
        random_state=config.RANDOM_SEED, stratify=y)
    model = build_model().fit(Xtr.tolist(), ytr)
    pred = model.predict(Xte.tolist())

    lines.append(f"\n## Task: {label_col}\n")
    lines.append(f"- test size: {len(yte)} (stratified {config.TEST_SIZE:.0%} hold-out)")
    lines.append(f"- accuracy: **{accuracy_score(yte, pred):.3f}**")
    lines.append(f"- macro F1: **{f1_score(yte, pred, average='macro'):.3f}**\n")
    lines.append("```\n" + classification_report(yte, pred, zero_division=0) + "```\n")
    labels = sorted(y.unique())
    lines.append("Confusion matrix (rows = truth, cols = pred, order "
                 f"{labels}):\n\n```\n{confusion_matrix(yte, pred, labels=labels)}\n```\n")
    lines.append("Per-language F1 (multilingual-fairness check):\n")
    lines.append("| language | n | macro F1 |")
    lines.append("|---|---|---|")
    for lang in sorted(lang_te.unique()):
        mask = (lang_te == lang).to_numpy()
        f1 = f1_score(yte[mask], pred[mask], average="macro", zero_division=0)
        lines.append(f"| {lang} | {int(mask.sum())} | {f1:.3f} |")


def main() -> None:
    config.ensure_dirs()
    df = load_messages()
    lines = [
        "# M2 metrics — TF-IDF+LR baseline",
        "",
        "> Honest-evaluation caveat: the dataset is synthetic and templated, so",
        "> near-duplicate wording across the split inflates these numbers. Treat",
        "> them as an upper bound; the per-language parity table is the part that",
        "> transfers (fairness requirement).",
    ]
    _fit_eval(df, "issue_type", lines)
    _fit_eval(df, "churn_signal", lines)
    out = config.M2_EVAL_DIR / "m2_metrics.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"[m2.evaluate] wrote {out}")


if __name__ == "__main__":
    main()
