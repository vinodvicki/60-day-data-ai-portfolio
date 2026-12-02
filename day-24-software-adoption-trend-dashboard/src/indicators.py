"""Day 24 — indicator formulas (plan §3.1).

Pure functions reused by the pipeline, notebook, app, and tests. No I/O
except through explicit arguments. Every function returns ``None`` or an
empty result on missing input and never raises on a single bad row —
except :func:`cohort_share`, whose mixed-group guard is a programmer
error and raises :class:`ValueError` by design.

Conventions: growth and CAGR are stored as fractions (0–1) in the
processed CSVs and displayed as percentages; cohort shares are
fractions summing to 1 within one group.
"""

from __future__ import annotations

import math

# The frozen 17-item scope (plan §3). Used only by the mixed-group guard
# in :func:`cohort_share` — shares are never computed across groups.
LANGUAGES: frozenset[str] = frozenset(
    {
        "JavaScript",
        "Python",
        "TypeScript",
        "Java",
        "C#",
        "Go",
        "Kotlin",
        "Rust",
        "Swift",
    }
)

FRAMEWORKS: frozenset[str] = frozenset(
    {
        "React",
        "Next.js",
        "Spring Boot",
        "Flask",
        "Django",
        "Laravel",
        "Angular",
        "Vue",
    }
)

GROWTH_CLIP_MIN = -0.50
GROWTH_CLIP_MAX = 2.00

# Momentum weights (plan §3.1): growth 0.40, scale 0.25, cadence 0.20,
# recency 0.15. The score is a relative ranking inside one group, not an
# absolute measure of adoption.
MOMENTUM_WEIGHTS: dict[str, float] = {
    "growth_norm": 0.40,
    "scale_norm": 0.25,
    "cadence_norm": 0.20,
    "recency": 0.15,
}


def yoy_growth(current: int | None, previous: int | None) -> float | None:
    """Year-over-year growth as a fraction, or None on missing input.

    ``g = (N(y) - N(y-1)) / N(y-1)``. Returns None when either count is
    missing or the previous count is not positive.
    """
    if current is None or previous is None or previous <= 0:
        return None
    return (current - previous) / previous


def cagr(n_2023: int | None, n_2025: int | None) -> float | None:
    """3-year compound growth as a fraction, or None on missing input.

    ``CAGR = (N(2025) / N(2023)) ** (1/2) - 1``. Returns None when
    either count is missing or the 2023 count is not positive.
    """
    if n_2023 is None or n_2025 is None or n_2023 <= 0 or n_2025 < 0:
        return None
    return math.pow(n_2025 / n_2023, 0.5) - 1


def cohort_share(counts: dict[str, int]) -> dict[str, float]:
    """Cohort shares (fractions summing to 1) within ONE group only.

    Raises :class:`ValueError` when the input mixes languages and
    frameworks — the two cohorts are measured on different bases
    (plan §3.1) and must never share one denominator.
    """
    if not counts:
        return {}
    keys = set(counts)
    in_languages = keys & set(LANGUAGES)
    in_frameworks = keys & set(FRAMEWORKS)
    if in_languages and in_frameworks:
        raise ValueError(
            "cohort_share must not mix languages and frameworks: "
            f"languages={sorted(in_languages)}, "
            f"frameworks={sorted(in_frameworks)}"
        )
    total = sum(counts.values())
    if total <= 0:
        return {item: 0.0 for item in counts}
    return {item: count / total for item, count in counts.items()}


def clip_growth(growth: float | None) -> float | None:
    """Clip a growth fraction to [-0.50, +2.00] (plan §3.1)."""
    if growth is None:
        return None
    return max(GROWTH_CLIP_MIN, min(GROWTH_CLIP_MAX, growth))


def min_max_norm(values: dict[str, float | None]) -> dict[str, float | None]:
    """Min–max normalise a dict of values to [0, 1].

    Missing values stay missing (never imputed). A degenerate range
    (all equal) maps every present value to 0.5, the neutral centre.
    """
    present = [v for v in values.values() if v is not None]
    if not present:
        return {key: None for key in values}
    low = min(present)
    high = max(present)
    if high == low:
        return {key: (0.5 if v is not None else None) for key, v in values.items()}
    return {
        key: ((v - low) / (high - low) if v is not None else None)
        for key, v in values.items()
    }


def momentum_score(components: dict[str, float | None]) -> float | None:
    """Adoption-momentum score (0–100) from normalised components.

    ``components`` must carry the four §3.1 components, each already
    normalised to [0, 1] within the item's group: ``growth_norm``,
    ``scale_norm``, ``cadence_norm``, ``recency``. Returns None — never
    an imputed value — when any component is missing.
    """
    weighted = 0.0
    for key, weight in MOMENTUM_WEIGHTS.items():
        value = components.get(key)
        if value is None:
            return None
        weighted += weight * value
    return 100.0 * weighted


def recency_score(days_since_push: int | None) -> float | None:
    """Recency component: ``1 - min(days, 365) / 365`` (already [0, 1])."""
    if days_since_push is None or days_since_push < 0:
        return None
    return 1.0 - min(days_since_push, 365) / 365


def recency_band(days_since_push: int | None) -> str:
    """Recency band: 'active' < 30 days, 'quiet' 30–180, 'stale' > 180."""
    if days_since_push is None:
        return "unknown"
    if days_since_push < 30:
        return "active"
    if days_since_push <= 180:
        return "quiet"
    return "stale"


def issues_per_1k_stars(issues: int | None, stars: int | None) -> float | None:
    """Open issues per 1,000 stars — a scale-free maintenance-load proxy."""
    if issues is None or stars is None or stars <= 0:
        return None
    return 1000.0 * issues / stars
