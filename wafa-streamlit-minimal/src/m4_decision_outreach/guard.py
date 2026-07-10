"""Hallucination guard: every fact in the draft must be traceable to the prompt.

The brief (Section 7, "Human in the loop, hallucination-guarded") requires us to note
where the LLM hallucinated and what guardrail we added. This is that guardrail: after
generation, we extract every number, percentage and date from the draft and check each
against the facts we actually provided (the approved offer budget, the extracted
entities, and the customer's own original message). Anything unaccounted for raises a
flag that the dashboard renders as a red badge for the human reviewer.

High precision by design: we only flag digit-bearing tokens and known date phrases, so we
raise a flag when the model genuinely invents a figure, not on ordinary prose.
"""
import re

_NUMBER = re.compile(r"\d[\d,]*\.?\d*")  # also catches the digits inside "4.5%"

# Date phrases the generator/entities use, in all four languages. Kept in sync with the
# DATES lexicon in M2's entity extractor (implementation.md section 5.3).
DATE_LEXICON = [
    "next month", "final month", "this month", "next week", "tomorrow", "today",
    "الشهر القادم", "agle mahine", "susunod na buwan",
]


def _norm(token: str) -> str:
    """Canonicalise a numeric token so 420, 420.0 and 420.00 all compare equal."""
    t = token.replace(",", "")
    try:
        f = float(t)
    except ValueError:
        return t
    return str(int(f)) if f == int(f) else f"{f:g}"


def _numbers(text: str):
    """Normalised set of numeric tokens in a string (commas stripped, 420.0 -> 420)."""
    return {_norm(n) for n in _NUMBER.findall(text or "")}


def collect_allowed(c4: dict, c2: dict, c1: dict, offer_budget_aed):
    """Build the set of facts the draft is allowed to reference.

    Returns ``(allowed_numbers, facts_text, allowed_dates)``:
      * allowed_numbers -- numeric tokens from the budget, entity amounts, and the
        customer's own message (customers may quote their own figures).
      * facts_text -- a flat string of all provided facts, for substring date checks.
      * allowed_dates -- date phrases present in the entities or the original message.
    """
    entities = (c2 or {}).get("entities", {}) or {}
    text_raw = (c1 or {}).get("text_raw", "") or ""

    fact_bits = [str(offer_budget_aed), text_raw]
    for key in ("amounts_aed", "dates", "products", "destinations"):
        for v in entities.get(key, []) or []:
            fact_bits.append(str(v))
    facts_text = " ".join(fact_bits)

    allowed_numbers = _numbers(facts_text)

    entity_dates = {str(d).lower() for d in entities.get("dates", []) or []}
    text_dates = {p for p in DATE_LEXICON if p.lower() in text_raw.lower()}
    allowed_dates = entity_dates | text_dates

    return allowed_numbers, facts_text, allowed_dates


def hallucination_flags(draft_text: str, allowed_numbers, allowed_dates):
    """Return ``(flags, details)``.

    ``flags`` uses the canonical contract strings (e.g. ``"amount_not_in_source"``) so the
    dashboard and audit stay stable. ``details`` lists the offending tokens for the eval
    log (eval/hallucinations.md); it is not part of the C5 contract.
    """
    flags, details = [], []
    draft = draft_text or ""

    draft_numbers = _numbers(draft)
    unexplained = sorted(n for n in draft_numbers if n not in allowed_numbers)
    if unexplained:
        flags.append("amount_not_in_source")
        details.extend(f"number:{n}" for n in unexplained)

    draft_lower = draft.lower()
    for phrase in DATE_LEXICON:
        if phrase.lower() in draft_lower and phrase.lower() not in {d.lower() for d in allowed_dates}:
            if "date_not_in_source" not in flags:
                flags.append("date_not_in_source")
            details.append(f"date:{phrase}")

    return flags, details
