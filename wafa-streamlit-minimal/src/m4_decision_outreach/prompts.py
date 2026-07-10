"""Outreach-drafting prompts. The SYSTEM prompt is an ETHICS ARTEFACT.

The brief (Section 7, "No dark patterns") requires the outreach-generation prompt to
explicitly constrain tone, and requires us to SHOW the prompt in the Ethics Statement.
So the SYSTEM string below is deliberately verbatim and stable -- quote it directly.
"""

LANG_NAMES = {"en": "English", "ar": "Arabic", "hi": "Hindi", "tl": "Tagalog"}

# --- The ethics-constrained system prompt (quoted verbatim in the Ethics Statement) ---
SYSTEM = """You draft short customer messages for Falcon Bank UAE.
Rules you must never break:
- Honest and warm; NO false urgency, NO hidden conditions, NO exploiting anxiety.
- Use ONLY the facts provided. Never invent amounts, rates, dates, or offers.
- If action is dignified_goodbye: thank the customer sincerely, offer smooth closure and
  transfer help, wish them well. NEVER attempt to retain them.
- Write in {language_name}, 60-120 words, respectful register, no emojis."""

USER = """Customer situation: {issue_type}, risk context: {risk_tier}.
Customer message (original): {text_raw}
Decided action: {action}. Approved offer budget: {offer_budget_aed} AED.
Known facts you may use: {entities}, segment {segment}.
Draft the outreach message."""

# A one-line human intent per action. Appended to the user prompt to steer the model, and
# reused by the template fallback drafter. These add NO new facts (no numbers/dates), so
# they cannot trip the hallucination guard.
ACTION_INTENT = {
    "dignified_goodbye": "Thank them sincerely, offer smooth account closure and transfer "
                         "help, and wish them well. Do not attempt to retain them.",
    "fee_waiver": "Acknowledge the fee concern, apologise, and offer to waive the fee "
                  "(within the approved budget). No conditions or fine print.",
    "rate_offer": "Acknowledge their concern and offer to review their rate/pricing "
                  "(within the approved budget). Be concrete but honest.",
    "rm_call": "Warmly offer a call with their dedicated relationship manager to help "
               "personally. No pressure, just support.",
    "service_fix": "Apologise for the technical trouble and assure them it is being fixed "
                   "with priority. Offer a simple next step.",
    "standard_service": "Answer helpfully and courteously. No retention offer, no pressure.",
}


def build_messages(action: str, language: str, c4: dict, c2: dict, c1: dict,
                   offer_budget_aed) -> tuple:
    """Render (system, user) prompt strings for the drafter.

    ``entities`` is passed through as the ONLY structured facts the model may use; the
    original text is passed so the model can match register, but the tone rules forbid it
    from inventing anything not present here.
    """
    language_name = LANG_NAMES.get(language, "English")
    entities = (c2 or {}).get("entities", {}) or {}
    system = SYSTEM.format(language_name=language_name)
    user = USER.format(
        issue_type=(c2 or {}).get("issue_type", "General_Query"),
        risk_tier=(c4 or {}).get("risk_tier", "Low"),
        text_raw=(c1 or {}).get("text_raw", ""),
        action=action,
        offer_budget_aed=offer_budget_aed,
        entities=entities,
        segment=(c4 or {}).get("segment", "Mass"),
    )
    user = user + "\nGoal: " + ACTION_INTENT.get(action, ACTION_INTENT["standard_service"])
    return system, user
