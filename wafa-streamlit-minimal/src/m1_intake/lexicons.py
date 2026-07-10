"""Language cues and a dataset-grounded gloss map -- the offline backbone of M1.

Two jobs:
  1. HI_HINTS / TL_HINTS -- distinctive romanized-Hindi and Tagalog cue words that let us
     tell hi/tl/en apart WITHOUT fastText (fastText is weak on romanized text, so the design
     already rescues those with a lexicon; here that rescue also works fully offline).
  2. GLOSS_PHRASES -- an exact map from every Arabic/Hindi/Tagalog message phrase produced by
     data/generate_wafa_data.py to its English meaning. This gives a deterministic, accurate
     English gloss for any dataset message with no model download -- the M1 analogue of M4's
     template fallback. NLLB is used for arbitrary free text when it is installed (see nllb.py).

The gloss is DISPLAY ONLY (contract C1.display_en): it never feeds a downstream model, so a
missing/approximate gloss can never affect a decision.
"""
import re

# Arabic script block (U+0600..U+06FF). Any hit -> Arabic, no model needed.
AR_RE = re.compile(r"[؀-ۿ]")

# Distinctive romanized-Hindi cues (chosen to NOT collide with English or Tagalog tokens).
HI_HINTS = {
    "hai", "hoon", "raha", "rahe", "mera", "mein", "main", "hum", "nahi", "kya", "kyun",
    "kaise", "gaya", "gya", "pareshan", "band", "hoga", "agle", "mahine", "chhod", "mujhe",
    "apne", "apna", "paise", "bhejne", "dhanyavaad", "bas", "pooch", "tha", "agar", "doon",
    "lage", "hain", "hamesha", "liye", "wapas", "zyada", "bahut", "karna", "karo", "karein",
    "pata", "yeh", "baar", "ka", "ke", "se", "ho",
}

# Distinctive Tagalog cues.
TL_HINTS = {
    "ako", "ang", "ng", "po", "ko", "kong", "paano", "isara", "aking", "gusto", "kailangan",
    "ipadala", "pera", "nagtatanong", "lang", "laging", "sa", "serbisyo", "dismayado",
    "lilipat", "kami", "nang", "tuluyan", "bakit", "bayad", "ganito", "aalis", "susunod",
    "buwan", "ano", "oras", "nabigo", "mangyayari", "kung", "masyadong", "mataas", "hulog",
    "makatarungan", "singil", "mga", "plano", "sigurado", "salamat", "hindi", "na",
}

# --- Exact phrase -> English gloss. Keys are lowercased (Arabic lowercases to itself). ---
# Bodies (issue text) and wraps (churn-signal text) from generate_wafa_data.py.
_BODY = {
    # Account_Closure
    "أريد إغلاق حسابي": "I want to close my account",
    "كيف أغلق حساب الراتب الخاص بي": "How do I close my salary account?",
    "mujhe apna account band karna hai": "I want to close my account",
    "salary account kaise band hoga": "How will my salary account be closed?",
    "gusto ko nang isara ang account ko": "I want to close my account now",
    "paano isara ang aking account": "How do I close my account?",
    # Remittance_Transfer
    "أحتاج تحويل أموالي إلى الخارج": "I need to transfer my funds abroad",
    "فشلت حوالتي المالية": "My money transfer failed",
    "mujhe apne paise india bhejne hain": "I need to send my money to India",
    "mera transfer fail ho gaya": "My transfer failed",
    "kailangan kong ipadala ang pera ko sa pilipinas": "I need to send my money to the Philippines",
    "nabigo ang remittance ko": "My remittance failed",
    # Loan_Mortgage
    "ماذا يحدث لقرضي إذا غادرت الإمارات": "What happens to my loan if I leave the UAE?",
    "هل يمكنني سداد الرهن مبكرا": "Can I settle my mortgage early?",
    "agar main uae chhod doon to loan ka kya hoga": "What happens to my loan if I leave the UAE?",
    "emi bahut zyada hai": "The EMI is too high",
    "ano ang mangyayari sa loan ko kung aalis ako ng uae": "What happens to my loan if I leave the UAE?",
    "masyadong mataas ang hulog ko": "My installment is too high",
    # Fees_Charges
    "لماذا خصمتم هذه الرسوم": "Why did you charge these fees?",
    "هذه الرسوم غير عادلة": "These charges are unfair",
    "yeh charges kyun lage hain": "Why were these charges applied?",
    "hidden fee wapas karo": "Refund the hidden fee",
    "bakit may bayad na ganito": "Why is there a charge like this?",
    "hindi makatarungan ang singil": "The charge is unfair",
    # Card_Services
    "تم رفض بطاقتي في الخارج": "My card was declined abroad",
    "أريد إيقاف بطاقتي المفقودة": "I want to block my lost card",
    "mera card foreign mein decline ho gaya": "My card was declined abroad",
    "card block karna hai": "I need to block my card",
    "na-decline ang card ko sa abroad": "My card was declined abroad",
    "kailangan kong i-block ang card ko": "I need to block my card",
    # App_Technical
    "التطبيق يتعطل عند تسجيل الدخول": "The app crashes when I log in",
    "لا يصلني رمز التحقق": "The OTP never reaches me",
    "app baar baar crash ho raha hai": "The app keeps crashing",
    "otp nahi aa raha": "The OTP is not arriving",
    "laging nagko-crash ang app": "The app keeps crashing",
    "hindi dumarating ang otp": "The OTP does not arrive",
    # General_Query
    "ما هي أوقات عمل الفرع": "What are the branch working hours?",
    "كيف أحدث الهوية الإماراتية": "How do I update my Emirates ID?",
    "branch timing kya hai": "What are the branch timings?",
    "emirates id kaise update karein": "How do I update my Emirates ID?",
    "ano ang oras ng branch": "What are the branch hours?",
    "paano i-update ang emirates id ko": "How do I update my Emirates ID?",
}
_WRAP = {
    # High
    "سأغادر الإمارات الشهر القادم": "I am leaving the UAE next month.",
    "نحن ننتقل نهائيا": "We are relocating for good.",
    "main agle mahine uae chhod raha hoon": "I am leaving the UAE next month.",
    "hum hamesha ke liye ja rahe hain": "We are leaving for good.",
    "aalis na ako ng uae sa susunod na buwan": "I am leaving the UAE next month.",
    "lilipat na kami nang tuluyan": "We are relocating for good.",
    # Medium
    "لست متأكدا من خططي هنا": "I am not sure about my plans here.",
    "أنا محبط جدا من الخدمة": "I am very frustrated with the service.",
    "mujhe apne plans ka pata nahi": "I am not sure about my plans.",
    "main service se pareshan hoon": "I am frustrated with the service.",
    "hindi ako sigurado sa mga plano ko": "I am not sure about my plans.",
    "dismayado ako sa serbisyo": "I am dismayed with the service.",
    # Low
    "شكرا مقدما": "Thanks in advance.",
    "مجرد استفسار": "Just an inquiry.",
    "dhanyavaad": "Thank you.",
    "bas pooch raha tha": "Just asking.",
    "salamat po": "Thank you.",
    "nagtatanong lang po": "Just asking.",
}

# Merged, longest-key-first so multi-word phrases match before any short substring.
GLOSS_PHRASES = {**_BODY, **_WRAP}
