"""Optional fastText lid.176 wrapper (the design's primary language-ID model).

Lazy and optional: the 131 MB ``models/lid.176.bin`` is NOT committed (see .gitignore) and
``fasttext`` need not be installed. When both are present, lid.py uses this as the primary
detector; when either is absent, ``predict`` raises and lid.py falls back to the offline
script + lexicon detector. Download once with scripts/warmup.py before the demo.
"""
from pathlib import Path

_MODEL = None


def model_path() -> Path:
    """Expected location of lid.176.bin: <repo_root>/models/lid.176.bin."""
    return Path(__file__).resolve().parents[2] / "models" / "lid.176.bin"


def predict(text: str):
    """Return ``(code, prob)`` from fastText. Raises if fasttext or the model is absent."""
    global _MODEL
    if _MODEL is None:
        import fasttext  # optional dependency
        p = model_path()
        if not p.exists():
            raise FileNotFoundError(f"fastText model not found: {p}")
        _MODEL = fasttext.load_model(str(p))
    labels, probs = _MODEL.predict((text or "").replace("\n", " "))
    code = labels[0].replace("__label__", "")
    return code, float(probs[0])
