"""Locate the shared contracts spine regardless of how this package is imported.

The documented layout (workflow.md section 4) puts the spine at ``src/contracts.py`` and
this package at ``src/m1_intake/``. Depending on how the integrator wires ``sys.path`` (repo
root on path, ``src`` on path, or the package imported bare) the spine may be importable as
``..contracts``, ``src.contracts`` or ``contracts``. Try all three so M1 never fails to
import during stitching.
"""

_mod = None
for _path in ("..contracts", "src.contracts", "contracts"):
    try:
        if _path == "..contracts":
            from .. import contracts as _mod  # type: ignore
        elif _path == "src.contracts":
            from src import contracts as _mod  # type: ignore
        else:
            import contracts as _mod  # type: ignore
        break
    except Exception:
        _mod = None
        continue

if _mod is None:  # pragma: no cover - only hit if the spine is genuinely absent
    raise ImportError(
        "Could not locate the shared contracts spine (src/contracts.py). "
        "Ensure the repo root or the 'src' directory is on sys.path."
    )

LANGS = _mod.LANGS
validate_c1 = _mod.validate_c1
validate_c2 = _mod.validate_c2
