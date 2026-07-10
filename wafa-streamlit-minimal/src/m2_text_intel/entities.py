"""Transparent, rule-based entity extraction for M2 (C2.entities).

Regex + curated lexicons — auditable and free; a learned NER is unjustifiable
at this data size (252 short templated messages). Canonical output shapes:

    amounts_aed  : ["AED 5000", ...]        (normalised, no thousands separators)
    products     : ["credit_card", ...]     (snake_case canonical names)
    destinations : ["India", ...]           (title-case place names)
    dates        : ["next month", ...]      (matched date phrases, lowercased EN
                                             or the original ar/hi/tl phrase)
"""
from __future__ import annotations

import re
from typing import Any, Dict, List

# ---------------------------------------------------------------------------
# Amounts (AED) — a number counts only with a currency marker on either side.
# ---------------------------------------------------------------------------
_AMOUNT_PREFIXED = re.compile(
    r"(?:AED|aed|Aed|د\.إ|درهم)\s*([0-9][0-9,\.]*)")
_AMOUNT_SUFFIXED = re.compile(
    r"([0-9][0-9,\.]*)\s*(?:AED|aed|Aed|dirhams?|dhs|درهم)")


def _norm_amount(raw: str) -> str | None:
    digits = raw.replace(",", "").rstrip(".")
    if not digits:
        return None
    try:
        val = float(digits)
    except ValueError:
        return None
    if val <= 0:
        return None
    return f"AED {int(val) if val == int(val) else val}"


# ---------------------------------------------------------------------------
# Products — curated lexicon, longest-phrase-first, canonical snake_case.
# ---------------------------------------------------------------------------
_PRODUCT_LEXICON: List[tuple] = [  # (phrase, canonical)
    ("salary account", "salary_account"),
    ("current account", "current_account"),
    ("savings account", "savings_account"),
    ("credit card", "credit_card"),
    ("debit card", "debit_card"),
    ("home loan", "mortgage"),
    ("mortgage", "mortgage"),
    ("personal loan", "loan"),
    ("loan", "loan"),
    ("emi", "emi"),
    ("remittance", "remittance"),
    ("transfer", "transfer"),
    ("otp", "otp"),
    ("app", "app"),
    ("card", "card"),
    ("account", "account"),
    # Arabic
    ("حساب الراتب", "salary_account"),
    ("بطاقة", "card"),
    ("حساب", "account"),
    ("تحويل", "transfer"),
    ("قرض", "loan"),
    ("التطبيق", "app"),
    # Hindi (romanized)
    ("karza", "loan"),
    ("paisa bhejna", "remittance"),
    # Tagalog
    ("pera", "transfer"),
]


# ---------------------------------------------------------------------------
# Destinations — home-country / relocation targets seen in the dataset.
# ---------------------------------------------------------------------------
_DESTINATIONS = [
    "India", "Pakistan", "Philippines", "Pilipinas", "Egypt", "Jordan",
    "Lebanon", "UK", "USA", "Canada", "Australia", "Kerala", "Mumbai",
    "Delhi", "Manila", "London", "Europe", "home country",
    "الهند", "باكستان", "الفلبين", "مصر", "بلدي",
]
_DEST_WORD = {d.lower(): d for d in _DESTINATIONS}


# ---------------------------------------------------------------------------
# Date phrases — EN + ar/hi/tl equivalents used by the generator templates.
# ---------------------------------------------------------------------------
_DATE_PHRASES = [
    "next month", "final month", "last month", "next week", "this month",
    "end of the month", "end of month", "tomorrow", "next year",
    "الشهر القادم", "الأسبوع القادم", "نهاية الشهر",
    "agle mahine", "agle hafte", "is mahine",
    "susunod na buwan", "susunod na linggo", "sa katapusan ng buwan",
]


def extract_entities(text: str) -> Dict[str, List[Any]]:
    """Extract amounts/products/destinations/dates from one raw message."""
    t = str(text or "")
    low = t.lower()

    amounts: List[str] = []
    for rx in (_AMOUNT_PREFIXED, _AMOUNT_SUFFIXED):
        for m in rx.finditer(t):
            norm = _norm_amount(m.group(1))
            if norm and norm not in amounts:
                amounts.append(norm)

    products: List[str] = []
    for phrase, canon in _PRODUCT_LEXICON:
        if phrase in low and canon not in products:
            products.append(canon)

    destinations: List[str] = []
    for key, canon in _DEST_WORD.items():
        if re.search(rf"(?<![^\W\d_]){re.escape(key)}(?![^\W\d_])", low, flags=re.UNICODE):
            if canon not in destinations:
                destinations.append(canon)

    dates: List[str] = []
    for phrase in _DATE_PHRASES:
        if phrase in low or phrase in t:
            if phrase not in dates:
                dates.append(phrase)

    return {
        "amounts_aed": amounts,
        "products": products,
        "destinations": destinations,
        "dates": dates,
    }


__all__ = ["extract_entities"]
