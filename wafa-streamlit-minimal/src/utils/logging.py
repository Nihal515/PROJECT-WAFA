"""Minimal, dependency-free logging helper with a consistent prefix."""
from __future__ import annotations

import sys
from datetime import datetime, timezone


def _ts() -> str:
    return datetime.now(timezone.utc).strftime("%H:%M:%S")


def log(msg: str, *, module: str = "wafa") -> None:
    """Print a timestamped log line to stderr (keeps stdout clean for data)."""
    print(f"[{_ts()}][{module}] {msg}", file=sys.stderr, flush=True)


def warn(msg: str, *, module: str = "wafa") -> None:
    log(f"WARNING: {msg}", module=module)
