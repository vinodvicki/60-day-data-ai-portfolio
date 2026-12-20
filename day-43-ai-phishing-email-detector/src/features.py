"""Text redaction and engineered features for Day 43 (original code).

All features are computed on redacted text so training, the committed
extracts and the dashboard prototype see exactly the same inputs.
"""

from __future__ import annotations

import hashlib
import math
import re

URL_RE = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
DIGITS_RE = re.compile(r"\d{4,}")
WS_RE = re.compile(r"\s+")
WORD_RE = re.compile(r"[a-z][a-z'-]*")

URGENCY = frozenset(
    [
        "urgent",
        "immediately",
        "expire",
        "expires",
        "expired",
        "suspended",
        "suspension",
        "verify",
        "verification",
        "confirm",
        "action",
        "required",
        "limited",
        "deadline",
        "warning",
        "alert",
        "unauthorized",
        "locked",
        "deactivated",
        "final",
        "notice",
        "respond",
        "now",
        "today",
    ]
)
CREDENTIAL = frozenset(
    [
        "password",
        "login",
        "signin",
        "account",
        "username",
        "credential",
        "credentials",
        "security",
        "code",
        "pin",
        "otp",
        "authentication",
        "identity",
        "update",
        "details",
        "billing",
        "payment",
        "invoice",
        "refund",
        "bank",
        "card",
        "wallet",
    ]
)
MONEY = frozenset(
    [
        "free",
        "prize",
        "winner",
        "won",
        "cash",
        "money",
        "dollar",
        "dollars",
        "gift",
        "offer",
        "discount",
        "claim",
        "reward",
        "bonus",
        "lottery",
        "million",
        "transfer",
        "funds",
    ]
)

FEATURE_NAMES = [
    "log_chars",
    "word_count",
    "url_count",
    "email_token_count",
    "digit_ratio",
    "caps_ratio",
    "exclamation_count",
    "question_count",
    "urgency_hits",
    "credential_hits",
    "money_hits",
    "subject_caps_ratio",
    "subject_exclamation",
    "has_html",
    "has_attachment",
]


ARTEFACT_RE = re.compile(
    r"\b(monkey|jose|nazario|spamassassin|taint|org)\b", re.IGNORECASE
)


def redact(text: str) -> str:
    """Replace URLs, e-mail addresses and long digit runs with tokens.

    Corpus-identity artefacts (recipient/corpus names such as the
    Nazario mailbox owner and SpamAssassin hostnames) are also removed:
    they identify the source corpus, not phishing, and would leak the
    label. This scrub was added after the first training run ranked
    those tokens among the strongest coefficients.
    """
    out = ARTEFACT_RE.sub(" ", text)
    out = URL_RE.sub(" urltoken ", out)
    out = EMAIL_RE.sub(" emailtoken ", out)
    out = DIGITS_RE.sub(" numtoken ", out)
    return WS_RE.sub(" ", out).strip()


def normalise_template(subject: str) -> str:
    """Campaign-template key: lowercase letters only, collapsed spaces."""
    lowered = re.sub(r"[^a-z ]+", " ", subject.lower())
    return WS_RE.sub(" ", lowered).strip()


def group_hash(subject: str, sender_domain_hash: str) -> str:
    """Leakage group: subject template + sender-domain hash."""
    raw = f"{normalise_template(subject)}|{sender_domain_hash}"
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


def dedupe_hash(subject: str, text: str) -> str:
    raw = normalise_template(subject) + "|" + normalise_template(text)
    return hashlib.sha256(raw.encode()).hexdigest()


def _caps_ratio(text: str) -> float:
    letters = [c for c in text if c.isalpha()]
    if not letters:
        return 0.0
    return sum(1 for c in letters if c.isupper()) / len(letters)


def engineered_features(
    subject: str, text: str, has_html: int = 0, has_attachment: int = 0
) -> dict[str, float]:
    """Transparent engineered features from redacted subject + body."""
    combined = f"{subject} {text}"
    words = WORD_RE.findall(combined.lower())
    digits = sum(1 for c in combined if c.isdigit())
    return {
        "log_chars": math.log1p(len(combined)),
        "word_count": float(len(words)),
        "url_count": float(combined.lower().count("urltoken")),
        "email_token_count": float(combined.lower().count("emailtoken")),
        "digit_ratio": digits / max(len(combined), 1),
        "caps_ratio": _caps_ratio(combined),
        "exclamation_count": float(combined.count("!")),
        "question_count": float(combined.count("?")),
        "urgency_hits": float(sum(1 for w in words if w in URGENCY)),
        "credential_hits": float(sum(1 for w in words if w in CREDENTIAL)),
        "money_hits": float(sum(1 for w in words if w in MONEY)),
        "subject_caps_ratio": _caps_ratio(subject),
        "subject_exclamation": float(subject.count("!")),
        "has_html": float(has_html),
        "has_attachment": float(has_attachment),
    }


def lexicon_score(subject: str, text: str, has_html: int = 0) -> float:
    """Transparent rule baseline in [0, 1); weights fixed in advance.

    score = 1 - exp(-raw/4) where raw counts urgency/credential/money
    hits, URLs and shouting signals. No fitting to any split.
    """
    f = engineered_features(subject, text, has_html=has_html)
    raw = (
        1.0 * f["urgency_hits"]
        + 1.0 * f["credential_hits"]
        + 0.7 * f["money_hits"]
        + 1.2 * min(f["url_count"], 3.0)
        + 0.5 * min(f["exclamation_count"], 4.0)
        + 2.0 * f["subject_caps_ratio"]
        + 0.5 * f["has_html"]
    )
    return 1.0 - math.exp(-raw / 4.0)
