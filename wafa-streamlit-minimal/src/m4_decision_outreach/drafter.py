"""Outreach drafters: the real open LLM, plus a zero-dependency fallback.

Design (Architecture Design Document, Section 5): the production drafter is
Qwen2.5-1.5B-Instruct -- chosen for genuinely good Arabic and 29+ language coverage --
loaded in 4-bit on a Colab T4 or via CPU. The documented fallback ladder is
Qwen2.5-0.5B -> FLAN-T5-base (English-only mode).

To that ladder we add one more rung below the models: a deterministic ``TemplateDrafter``
with NO heavy dependencies. It exists so that ``run_m4`` -- and therefore M5's dashboard
thin-thread and the integrator's tests -- runs on any machine without downloading a 1.5B
model or installing torch. It is English-only, exactly like the FLAN-T5 fallback the
design already sanctions, and its output uses only provided facts so it always passes the
hallucination guard.

Backend selection via the ``WAFA_LLM`` environment variable:
    qwen      (default) real Qwen2.5-1.5B-Instruct, ladder to 0.5B then flan then template
    flan      FLAN-T5-base (English-only)
    template  / off      force the deterministic fallback (no model download)
"""
import os

# Model ladder, largest/best first. Each entry: (hf_name, kind).
_QWEN_LADDER = [
    ("Qwen/Qwen2.5-1.5B-Instruct", "causal"),
    ("Qwen/Qwen2.5-0.5B-Instruct", "causal"),
    ("google/flan-t5-base", "seq2seq"),
]
_FLAN_ONLY = [("google/flan-t5-base", "seq2seq")]

_CACHED = None  # module-level singleton so the model loads at most once.


# --------------------------------------------------------------------------------------
# Template fallback (no heavy deps) -- English-only, facts-only.
# --------------------------------------------------------------------------------------
class TemplateDrafter:
    """Deterministic English drafts. The bottom rung of the fallback ladder.

    Uses only the approved offer budget as a figure, so it never trips the guard. For a
    non-English customer it still returns English and reports ``outreach_language='en'``
    plus a ``language_fallback_en`` flag -- honest about the degradation, matching the
    C5 contract's documented "en fallback".
    """
    name = "template-fallback-v1"

    _TEMPLATES = {
        "dignified_goodbye": (
            "Dear valued customer, thank you sincerely for banking with Falcon Bank UAE. "
            "We understand you are moving on, and we want your account closure and any "
            "final transfers to be as smooth and simple as possible. Our team will help "
            "you settle everything and move your funds wherever you need them. It has been "
            "a genuine privilege to serve you and your family. We wish you all the very "
            "best for what lies ahead, and you will always be welcome back with us."),
        "fee_waiver": (
            "Dear valued customer, thank you for reaching out, and we are sorry the recent "
            "charge caused concern. We have reviewed your account and would be glad to "
            "waive this fee for you, up to {budget} AED, with no conditions attached. "
            "Keeping your trust matters more to us than the charge. If there is anything "
            "else we can make right, please tell us -- we are here to help."),
        "rate_offer": (
            "Dear valued customer, thank you for sharing your concern with us. We value "
            "your relationship and would like to review your current rate to find a better "
            "fit for you, with support of up to {budget} AED where it applies. Everything "
            "will be explained clearly and honestly, with no hidden conditions. Please let "
            "us know a good time to go through the details together."),
        "rm_call": (
            "Dear valued customer, thank you for being with Falcon Bank UAE. We would like "
            "your dedicated relationship manager to reach out personally to understand how "
            "we can best support you right now. There is no obligation at all -- just a "
            "conversation, at a time that suits you, to make sure you are getting the most "
            "from your banking with us. Please let us know when would be convenient."),
        "service_fix": (
            "Dear valued customer, thank you for letting us know, and we are sorry for the "
            "technical trouble you experienced. Our team is treating this as a priority and "
            "is working to resolve it as quickly as possible. In the meantime, please reach "
            "out to us directly and we will help you complete what you need. We appreciate "
            "your patience and your continued trust in us."),
        "standard_service": (
            "Dear valued customer, thank you for contacting Falcon Bank UAE. We are happy "
            "to help with your query and will make sure you have everything you need. If "
            "there is anything further we can do for you, please do not hesitate to let us "
            "know -- we are always glad to assist. Thank you for banking with us."),
    }

    def draft(self, action, language, entities, budget, system, user, c1):
        body = self._TEMPLATES.get(action, self._TEMPLATES["standard_service"])
        text = body.format(budget=_fmt_budget(budget))
        meta = {"model": self.name, "quant": "none", "backend": "template"}
        extra_flags = []
        out_lang = language
        if language != "en":
            out_lang = "en"
            extra_flags.append("language_fallback_en")
        return text, meta, out_lang, extra_flags


# --------------------------------------------------------------------------------------
# Real LLM drafter -- transformers (Qwen causal / FLAN-T5 seq2seq).
# --------------------------------------------------------------------------------------
class TransformersDrafter:
    """Loads the first model in ``ladder`` that successfully loads and generates.

    Lazy: nothing is imported or downloaded until the first ``draft`` call. If transformers
    or torch are missing, construction raises and ``get_drafter`` drops to the template
    fallback.
    """

    def __init__(self, ladder):
        import torch  # noqa: F401  (fail fast here if torch is absent)
        self._ladder = ladder
        self._model = None
        self._tok = None
        self._kind = None
        self._name = None

    def _ensure_loaded(self):
        if self._model is not None:
            return
        import torch
        from transformers import (AutoTokenizer, AutoModelForCausalLM,
                                   AutoModelForSeq2SeqLM)

        want_4bit = False
        quant_cfg = None
        if torch.cuda.is_available():
            try:  # 4-bit only helps (and only works) on GPU with bitsandbytes present.
                from transformers import BitsAndBytesConfig
                quant_cfg = BitsAndBytesConfig(load_in_4bit=True,
                                               bnb_4bit_compute_dtype=torch.float16)
                want_4bit = True
            except Exception:
                quant_cfg = None

        last_err = None
        for name, kind in self._ladder:
            try:
                tok = AutoTokenizer.from_pretrained(name)
                cls = AutoModelForCausalLM if kind == "causal" else AutoModelForSeq2SeqLM
                kwargs = {}
                if quant_cfg is not None and kind == "causal":
                    kwargs["quantization_config"] = quant_cfg
                    kwargs["device_map"] = "auto"
                model = cls.from_pretrained(name, **kwargs)
                if quant_cfg is None and torch.cuda.is_available():
                    model = model.to("cuda")
                self._tok, self._model, self._kind, self._name = tok, model, kind, name
                self._quant = "4bit" if want_4bit and kind == "causal" else "none"
                return
            except Exception as e:  # try the next rung
                last_err = e
                continue
        raise RuntimeError(f"No model in the ladder could be loaded: {last_err}")

    def draft(self, action, language, entities, budget, system, user, c1):
        self._ensure_loaded()
        import torch
        if self._kind == "causal":
            messages = [{"role": "system", "content": system},
                        {"role": "user", "content": user}]
            prompt = self._tok.apply_chat_template(
                messages, tokenize=False, add_generation_prompt=True)
            inputs = self._tok(prompt, return_tensors="pt").to(self._model.device)
            with torch.no_grad():
                out = self._model.generate(**inputs, max_new_tokens=220, do_sample=True,
                                           temperature=0.7, top_p=0.9,
                                           pad_token_id=self._tok.eos_token_id)
            text = self._tok.decode(out[0][inputs["input_ids"].shape[1]:],
                                    skip_special_tokens=True).strip()
            out_lang = language
        else:  # seq2seq (FLAN-T5) -- English-only per the design's fallback.
            flan_prompt = system + "\n\n" + user
            inputs = self._tok(flan_prompt, return_tensors="pt",
                               truncation=True, max_length=1024).to(self._model.device)
            with torch.no_grad():
                out = self._model.generate(**inputs, max_new_tokens=220, do_sample=True,
                                           temperature=0.7, top_p=0.9)
            text = self._tok.decode(out[0], skip_special_tokens=True).strip()
            out_lang = "en"  # FLAN-T5 is English-only

        extra_flags = []
        if self._kind == "seq2seq" and language != "en":
            out_lang = "en"
            extra_flags.append("language_fallback_en")
        meta = {"model": self._name, "quant": getattr(self, "_quant", "none"),
                "backend": "transformers"}
        return text, meta, out_lang, extra_flags


def _fmt_budget(budget) -> str:
    """Render an offer budget as a clean AED figure (no trailing .0)."""
    try:
        b = float(budget)
    except (TypeError, ValueError):
        return str(budget)
    return str(int(b)) if b == int(b) else f"{b:.2f}"


def get_drafter(force: str = None):
    """Return the active drafter singleton, honouring ``WAFA_LLM`` (or ``force``)."""
    global _CACHED
    mode = (force or os.environ.get("WAFA_LLM", "qwen")).lower()

    if force is not None:
        return _build(mode)
    if _CACHED is None:
        _CACHED = _build(mode)
    return _CACHED


def _build(mode: str):
    if mode in ("template", "off", "none"):
        return TemplateDrafter()
    ladder = _FLAN_ONLY if mode == "flan" else _QWEN_LADDER
    try:
        return TransformersDrafter(ladder)
    except Exception:
        # torch/transformers unavailable -> deterministic fallback so M4 always runs.
        return TemplateDrafter()
