"""NLLB-200-distilled-600M translation wrapper -- the real gloss engine (DISPLAY ONLY).

Design (Architecture Design Document, Section 5): one free model covering all four
languages including Tagalog, ~2.5 GB, 1-3 s/message on laptop CPU -- acceptable because the
gloss is cosmetic and its errors cannot propagate into any decision.

Lazy: transformers is only imported on first use, so importing M1 never requires it. When
transformers/torch are absent, gloss.py falls back to the dataset-grounded phrase map, so
M1 still runs. Romanized Hindi has no native NLLB code; we map it to hin_Deva and accept
mediocre quality (documented in eval/language_parity.md) -- the phrase map covers the
provided data exactly, so this only matters for arbitrary free text.
"""

# FLORES-200 codes. Romanized Hindi -> hin_Deva (closest valid code; quality mediocre).
SRC_CODE = {"en": "eng_Latn", "ar": "arb_Arab", "hi": "hin_Deva", "tl": "tgl_Latn"}
TGT_DEFAULT = "eng_Latn"

_PIPE = None


def _load():
    global _PIPE
    if _PIPE is None:
        from transformers import pipeline  # imported lazily on first use
        _PIPE = pipeline("translation", model="facebook/nllb-200-distilled-600M")
    return _PIPE


def translate(text: str, lang: str, tgt: str = TGT_DEFAULT) -> str:
    """Translate ``text`` (in ``lang``) to English. Raises if transformers is unavailable."""
    src = SRC_CODE.get(lang, "eng_Latn")
    pipe = _load()
    out = pipe(text, src_lang=src, tgt_lang=tgt, max_length=200)
    return out[0]["translation_text"]
