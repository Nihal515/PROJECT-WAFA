# M4 — Decision & Outreach (Capability 3: ACT)

Decides the retention action for an at-risk customer and drafts the outreach message,
then guards and validates it. Consumes **C4 + C2 (+ C1)**, produces **C5**.

## Public API — what the integrator calls

```python
from src.m4_decision_outreach import run_m4      # canonical name (workflow.md DoD)
# or, matching the dashboard skeleton in implementation.md §8:
import src.m4_decision_outreach as m4;  m4.run(c4, c2, c1)

c5 = run_m4(c4, c2, c1)      # c1 is OPTIONAL — see below
```

- **`run_m4(c4, c2, c1=None, drafter=None) -> C5`** — pure function. Returns a dict that
  passes `contracts.validate_c5`.
- `c1` is optional. Only `c1["language"]` and `c1["text_raw"]` are read, both degrade
  gracefully (English / empty), so **M4 runs from C4 + C2 alone** if M1 isn't wired yet.
- `drafter=` lets you inject a drafter (e.g. force the template drafter in tests).

## Inputs / output (frozen contracts)

| | Contract | Keys M4 reads |
|---|---|---|
| in | **C4** RiskAssessment | `risk_tier`, `confirmed_leaver`, `segment`, `clv_estimate_aed`, `customer_id`, `message_id` |
| in | **C2** TextSignals | `issue_type`, `entities`, `churn_signal`, `customer_id`, `message_id` |
| in | **C1** EnrichedMessage *(optional)* | `language`, `text_raw` |
| out | **C5** ActionPacket | `action`, `rule_trace`, `offer_budget_aed`, `outreach_language`, `draft_text`, `guard_flags`, `llm_meta` |

M4 only **adds** keys; it never renames or removes one (per the frozen-contract rule).

## The LLM — runs everywhere, best model when available

Backend is chosen by the `WAFA_LLM` environment variable:

| `WAFA_LLM` | Backend | Needs |
|---|---|---|
| `qwen` *(default)* | Qwen2.5-1.5B-Instruct → 0.5B → FLAN-T5-base ladder | `transformers`, `torch` (+ `bitsandbytes` for 4-bit on GPU) |
| `flan` | FLAN-T5-base (English-only) | `transformers`, `torch` |
| `template` / `off` | Deterministic template drafter (English-only) | **nothing** — pure Python |

**If `transformers`/`torch` are absent, M4 automatically falls back to the template
drafter** so the pipeline never crashes. That is why the dashboard thin-thread and the
test suite run on any laptop with no model download. On the demo laptop / Colab, install
the LLM deps and leave `WAFA_LLM` unset to get real Qwen drafting in the customer's
language. The model loads once (module-level singleton).

```bash
# Force the no-dependency fallback (CI, M5 thin-thread, offline dev):
export WAFA_LLM=template
```

## Guardrails baked in
- **Transparent rules** (`rules.py`): 7 ordered rules, first match wins; the fired rule is
  copied verbatim into `C5.rule_trace`. R1 (dignified goodbye for confirmed leavers) is
  first and unconditional — a leaver is never routed into a retention offer.
- **Offer economics** (`economics.py`): every monetary offer is capped at `min(2% CLV, hard_cap)`.
- **Hallucination guard** (`guard.py`): figures/dates in the draft that aren't in the
  provided facts raise `amount_not_in_source` / `date_not_in_source` in `C5.guard_flags`.
- **Ethics prompt** (`prompts.py::SYSTEM`): tone constraints, quoted verbatim in the Ethics Statement.

## Run it

```bash
python scripts/make_fixtures.py   # regenerate fixtures/c1,c2,c4,c5_samples.json
python tests/test_m4.py           # 10 tests (pytest-compatible); or: pytest tests/test_m4.py
python scripts/bakeoff.py         # Qwen vs FLAN-T5 drafts -> eval/m4_bakeoff_generated.md
```

## Files
```
m4_decision_outreach/
├── __init__.py     public API (run_m4, run, decide, SYSTEM, USER, get_drafter)
├── pipeline.py     run_m4(c4, c2, c1) -> C5   (the entry point)
├── rules.py        decide(c4, c2) -> (action, budget, trace)   — transparent rules table
├── economics.py    2%-of-CLV offer cap
├── prompts.py      SYSTEM/USER tone-constrained prompts (ethics artefact)
├── drafter.py      Qwen / FLAN-T5 / template drafters + fallback ladder
├── guard.py        hallucination guard -> guard_flags
└── _compat.py      locates the shared contracts spine on any sys.path layout
```
