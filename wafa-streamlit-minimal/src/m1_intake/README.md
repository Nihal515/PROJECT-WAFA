# M1 — Intake & Language (feeds Capability 1: LISTEN)

Turns a raw multilingual customer message into an **EnrichedMessage (C1)**: detected
language + confidence, plus a **display-only** English gloss for the agent. Produces C1;
consumes nothing but raw text.

## Public API — what the integrator calls

```python
from src.m1_intake import run_m1        # canonical name (workflow.md DoD)
# or, matching the dashboard skeleton in implementation.md §8:
import src.m1_intake as m1;  m1.run(text, forced_lang)

c1 = run_m1(text, forced_lang=None, message_id=None, customer_id=None, gloss=True)
```

- **`run_m1(text, forced_lang=None, message_id=None, customer_id=None, gloss=True) -> C1`** —
  pure function; returns a dict that passes `contracts.validate_c1`.
- `forced_lang` = the dashboard's manual override / agent-selected language; it wins over
  detection and returns confidence 1.0.
- `message_id` / `customer_id` default to `"M_LIVE"` / `"UNKNOWN"` for a live pasted message;
  M5 fills real ids once a customer is selected.
- `gloss=False` skips the (optionally heavy) English gloss and returns raw text as `display_en`.

## Output (frozen contract C1)
| key | meaning |
|---|---|
| `message_id`, `customer_id` | identifiers carried through |
| `text_raw` | the original message, **untouched** |
| `language` | one of `en/ar/hi/tl` |
| `lang_confidence` | 0–1; **< 0.80 → dashboard asks the agent to confirm** |
| `display_en` | English gloss, **DISPLAY ONLY — never a model input downstream** |

## How language ID works (impl §4)
1. **Arabic** → Unicode script rule → `ar`, conf 0.99 (beats any model).
2. **fastText lid.176** classifies the rest **when installed** (`fasttext_model.py` + `scripts/warmup.py`).
3. **Romanized Hindi / Tagalog** are fastText's weak spot → cue-word lexicons (`lexicons.py`)
   rescue them at conf 0.75 (< 0.80, so the agent confirms).
4. **No fastText installed?** The script rule + lexicons run **fully offline** — 100% accuracy
   on the provided `messages.csv` (see `eval/language_accuracy.md`).

## How the gloss works (impl §4, arch §5)
`gloss_en` picks the best available, in order: (1) exact **dataset phrase map** (offline,
covers 100% of the provided non-English messages); (2) **NLLB-200-distilled-600M** for
arbitrary free text when `transformers` is installed; (3) passthrough of the original.
Set `WAFA_GLOSS=template` to force the offline path (no 2.5 GB download) — used by tests/CI.

## Run it
```bash
python scripts/make_fixtures.py     # regenerate fixtures/c1_samples.json
python scripts/eval_language.py     # accuracy + confusion vs messages.csv
python tests/test_m1.py             # 11 tests (pytest-compatible)
python scripts/warmup.py            # pre-cache fastText (add --with-nllb for the gloss model)
```

## Files
```
m1_intake/
├── __init__.py         public API (run_m1, run, detect_language, gloss_en)
├── pipeline.py         run_m1(text, ...) -> C1   (the entry point)
├── lid.py              detect_language(text, forced) -> (lang, confidence)
├── lexicons.py         Arabic regex, hi/tl cue words, dataset gloss phrase map
├── gloss.py            gloss_en(text, lang) -> str  (display-only, 3-tier fallback)
├── nllb.py             NLLB-200 translation wrapper (lazy, optional)
├── fasttext_model.py   fastText lid.176 wrapper (lazy, optional)
└── _compat.py          locates the shared contracts spine on any sys.path layout
```
