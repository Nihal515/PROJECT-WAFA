"""Reproducibility helpers: one place to seed everything and record it."""
from __future__ import annotations

import json
import os
import random
from pathlib import Path
from typing import Any, Dict

from ..config import RANDOM_SEED


def set_global_seed(seed: int = RANDOM_SEED) -> int:
    """Seed Python, NumPy, and (if present) torch. Returns the seed used."""
    os.environ["PYTHONHASHSEED"] = str(seed)
    random.seed(seed)
    try:
        import numpy as np

        np.random.seed(seed)
    except Exception:
        pass
    try:  # torch is optional (heavy stack)
        import torch

        torch.manual_seed(seed)
        if torch.cuda.is_available():
            torch.cuda.manual_seed_all(seed)
    except Exception:
        pass
    return seed


def write_run_meta(path: Path, extra: Dict[str, Any] | None = None) -> Dict[str, Any]:
    """Persist a small run-metadata record (seed + versions) next to artefacts.

    Kept dependency-light and failure-tolerant so it never blocks a run.
    """
    meta: Dict[str, Any] = {"random_seed": RANDOM_SEED, "test_size": None}
    try:
        import sklearn

        meta["sklearn_version"] = sklearn.__version__
    except Exception:
        meta["sklearn_version"] = "not available"
    try:
        import sys

        meta["python_version"] = sys.version.split()[0]
    except Exception:
        pass
    if extra:
        meta.update(extra)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    except Exception:
        pass
    return meta
