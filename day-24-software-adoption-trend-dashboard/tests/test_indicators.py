"""Day 24 — indicator formula tests (plan §3.1).

Hand-computed values come from the brief's probed counts (§1.3):
Python 2023 = 3,213,664, 2024 = 4,035,345, 2025 = 6,865,435;
JavaScript 2024 = 6,144,960, 2025 = 7,322,585; TypeScript 2024 =
2,251,207, 2025 = 4,500,458; cpython 9,380 issues / 78,505 stars;
react 1,652 issues / 253,006 stars.
"""

from __future__ import annotations

import pytest

from src.indicators import (
    cagr,
    clip_growth,
    cohort_share,
    issues_per_1k_stars,
    min_max_norm,
    momentum_score,
    recency_band,
    recency_score,
    yoy_growth,
)


def test_yoy_growth_python_2024_to_2025() -> None:
    """Python YoY 2024→2025: (6,865,435 − 4,035,345) / 4,035,345."""
    assert yoy_growth(6_865_435, 4_035_345) == pytest.approx(0.7013, abs=0.0001)


def test_yoy_growth_javascript_2024_to_2025() -> None:
    """JavaScript YoY 2024→2025: (7,322,585 − 6,144,960) / 6,144,960."""
    assert yoy_growth(7_322_585, 6_144_960) == pytest.approx(0.1916, abs=0.0001)


def test_yoy_growth_typescript_2024_to_2025() -> None:
    """TypeScript YoY 2024→2025: (4,500,458 − 2,251,207) / 2,251,207."""
    assert yoy_growth(4_500_458, 2_251_207) == pytest.approx(0.9991, abs=0.0001)


def test_yoy_growth_missing_inputs() -> None:
    """Missing or non-positive previous count returns None, never raises."""
    assert yoy_growth(None, 100) is None
    assert yoy_growth(100, None) is None
    assert yoy_growth(100, 0) is None


def test_cagr_python_3y() -> None:
    """Python 3y CAGR: (6,865,435 / 3,213,664) ** (1/2) − 1."""
    assert cagr(3_213_664, 6_865_435) == pytest.approx(0.4616, abs=0.0001)


def test_cagr_missing_inputs() -> None:
    """Missing or non-positive base count returns None."""
    assert cagr(None, 100) is None
    assert cagr(100, None) is None
    assert cagr(0, 100) is None


def test_cohort_share_sums_to_one_within_group() -> None:
    """Language shares sum to 1; JavaScript's share uses the recomputed
    total 23,540,972 (plan §12 item 5), not the brief's printed total."""
    counts = {
        "JavaScript": 7_322_585,
        "Python": 6_865_435,
        "TypeScript": 4_500_458,
        "Java": 2_630_674,
        "C#": 1_080_086,
        "Go": 389_466,
        "Kotlin": 355_777,
        "Rust": 243_503,
        "Swift": 152_988,
    }
    shares = cohort_share(counts)
    assert sum(shares.values()) == pytest.approx(1.0, abs=1e-9)
    assert shares["JavaScript"] == pytest.approx(0.3111, abs=0.0001)
    assert shares["Python"] == pytest.approx(0.2917, abs=0.0001)


def test_cohort_share_mixed_groups_raise() -> None:
    """Mixing a language and a framework in one share raises ValueError."""
    with pytest.raises(ValueError, match="must not mix"):
        cohort_share({"Python": 100, "React": 50})


def test_cohort_share_empty() -> None:
    """An empty input returns an empty dict."""
    assert cohort_share({}) == {}


def test_clip_growth_bounds() -> None:
    """Growth is clipped to [−0.50, +2.00] (plan §3.1)."""
    assert clip_growth(3.5) == 2.00
    assert clip_growth(-0.9) == -0.50
    assert clip_growth(0.7013) == pytest.approx(0.7013)
    assert clip_growth(None) is None


def test_min_max_norm() -> None:
    """Min–max normalisation maps the min to 0 and the max to 1."""
    values = {"a": 0.0, "b": 0.5, "c": 1.0, "d": None}
    normed = min_max_norm(values)
    assert normed == {"a": 0.0, "b": 0.5, "c": 1.0, "d": None}


def test_min_max_norm_degenerate_range() -> None:
    """All-equal values map to the neutral centre 0.5."""
    assert min_max_norm({"a": 3.0, "b": 3.0}) == {"a": 0.5, "b": 0.5}


def test_momentum_score_hand_worked_fixture() -> None:
    """Momentum formula on a hand-worked fixture with the §3.1 weights.

    100 × (0.40×0.8 + 0.25×0.5 + 0.20×0.25 + 0.15×0.9) = 63.0.
    """
    components: dict[str, float | None] = {
        "growth_norm": 0.8,
        "scale_norm": 0.5,
        "cadence_norm": 0.25,
        "recency": 0.9,
    }
    assert momentum_score(components) == pytest.approx(63.0, abs=0.001)


def test_momentum_score_all_ones_is_100() -> None:
    """All components at 1.0 give a score of 100."""
    components: dict[str, float | None] = {
        "growth_norm": 1.0,
        "scale_norm": 1.0,
        "cadence_norm": 1.0,
        "recency": 1.0,
    }
    assert momentum_score(components) == pytest.approx(100.0)


def test_momentum_score_missing_component_is_none() -> None:
    """A missing component is never imputed — the score is None."""
    components: dict[str, float | None] = {
        "growth_norm": 0.8,
        "scale_norm": None,
        "cadence_norm": 0.25,
        "recency": 0.9,
    }
    assert momentum_score(components) is None


def test_recency_score() -> None:
    """Recency: 1 − min(days, 365) / 365."""
    assert recency_score(0) == pytest.approx(1.0)
    assert recency_score(365) == pytest.approx(0.0)
    assert recency_score(500) == pytest.approx(0.0)
    assert recency_score(73) == pytest.approx(0.8, abs=0.001)
    assert recency_score(None) is None


def test_recency_band_boundaries() -> None:
    """Bands: active < 30 days, quiet 30–180, stale > 180."""
    assert recency_band(0) == "active"
    assert recency_band(29) == "active"
    assert recency_band(30) == "quiet"
    assert recency_band(180) == "quiet"
    assert recency_band(181) == "stale"
    assert recency_band(None) == "unknown"


def test_issues_per_1k_stars_verified_examples() -> None:
    """Verified examples (brief §2.2): cpython 119.5, react 6.5."""
    assert issues_per_1k_stars(9_380, 78_505) == pytest.approx(119.5, abs=0.1)
    assert issues_per_1k_stars(1_652, 253_006) == pytest.approx(6.5, abs=0.1)


def test_issues_per_1k_stars_missing() -> None:
    """Missing inputs or zero stars return None."""
    assert issues_per_1k_stars(None, 100) is None
    assert issues_per_1k_stars(10, None) is None
    assert issues_per_1k_stars(10, 0) is None
