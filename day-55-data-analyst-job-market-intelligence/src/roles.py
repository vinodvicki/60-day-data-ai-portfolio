"""Title-only role classification (plan section 4.1).

A title is tested against every pattern; ``role`` is the first match in
priority order and ``matches`` lists all matches in priority order so
priority-rule assignments stay inspectable. The management guard stops
practitioner patterns matching leadership titles such as "Head of
Analytics Engineering" or "Director, Data Science".
"""

from __future__ import annotations

import re
from dataclasses import dataclass

ROLE_ORDER: list[str] = [
    "Analytics Engineer",
    "BI Analyst",
    "Data Scientist",
    "Data Analyst",
    "Data Engineer",
    "ML/AI Engineer",
    "Other Analyst",
    "Other data role",
]

ANALYST_FAMILY: frozenset[str] = frozenset(
    {"Data Analyst", "BI Analyst", "Other Analyst"}
)

ROLE_TO_SCOPE: dict[str, str] = {
    "Analytics Engineer": "analytics_engineer",
    "BI Analyst": "bi_analyst",
    "Data Scientist": "data_scientist",
    "Data Analyst": "data_analyst",
    "Data Engineer": "data_engineer",
    "ML/AI Engineer": "ml_ai_engineer",
    "Other Analyst": "other_analyst",
    "Other data role": "other_data_role",
}

# Scope order for skill tables (plan section 6.1).
SCOPE_ORDER: list[str] = [
    "universe",
    "analyst_family",
    "data_analyst",
    "bi_analyst",
    "other_analyst",
    "data_scientist",
    "analytics_engineer",
    "data_engineer",
    "ml_ai_engineer",
    "other_data_role",
]

SCOPE_LABELS: dict[str, str] = {
    "universe": "Universe (all snapshot postings)",
    "analyst_family": "Analyst family",
    **{scope: role for role, scope in ROLE_TO_SCOPE.items()},
}

_MANAGEMENT_GUARD = re.compile(
    r"\b(?:head\s+of|director|vp|vice\s+president|chief)\b", re.IGNORECASE
)

# (role, pattern, practitioner) — practitioner patterns are suppressed by
# the management guard; "Other Analyst" is not (plan section 4.1).
_PATTERNS: list[tuple[str, re.Pattern[str], bool]] = [
    (
        "Analytics Engineer",
        re.compile(r"\banalytics\s+engineer\b", re.IGNORECASE),
        True,
    ),
    (
        "BI Analyst",
        re.compile(
            r"\bbi\s+(?:data\s+)?analyst\b" r"|\bbusiness\s+intelligence\s+analyst\b",
            re.IGNORECASE,
        ),
        True,
    ),
    ("Data Scientist", re.compile(r"\bdata\s+scientist\b", re.IGNORECASE), True),
    ("Data Analyst", re.compile(r"\bdata\s+analyst\b", re.IGNORECASE), True),
    ("Data Engineer", re.compile(r"\bdata\s+engineer\b", re.IGNORECASE), True),
    (
        "ML/AI Engineer",
        re.compile(
            r"\bmachine\s+learning\s+engineer\b"
            r"|\bml\s+engineer\b|\bai\s+engineer\b",
            re.IGNORECASE,
        ),
        True,
    ),
    ("Other Analyst", re.compile(r"\banalyst\b", re.IGNORECASE), False),
]


@dataclass(frozen=True)
class RoleMatch:
    """Classification result for one title."""

    role: str
    matches: list[str]
    is_analyst_family: bool


def normalize_title(title: str) -> str:
    """Strip and collapse internal whitespace."""
    return " ".join(title.split())


def classify_title(title: str) -> RoleMatch:
    """Classify a job title into exactly one role (priority order)."""
    text = normalize_title(title)
    guarded = bool(_MANAGEMENT_GUARD.search(text))
    matches: list[str] = []
    for role, pattern, practitioner in _PATTERNS:
        if guarded and practitioner:
            continue
        if pattern.search(text):
            matches.append(role)
    role = matches[0] if matches else "Other data role"
    return RoleMatch(
        role=role, matches=matches, is_analyst_family=role in ANALYST_FAMILY
    )
