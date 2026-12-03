"""Day 26 — Student Dropout Risk Explorer: statistics helpers.

Pure functions; no I/O except through explicit arguments. Every
group rate is reported with its n, and no rate is ever returned for
a group level with n < 30 (plan §0 thin-cell rule): such a level is
dropped from the returned frame, never silently reported.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
from scipy import stats as scipy_stats

Z_95 = 1.96

# Human-readable level labels, keyed by grouping name (plan §4).
LEVEL_LABELS: dict[str, dict[object, str]] = {
    "gender": {0: "female", 1: "male"},
    "scholarship": {0: "no", 1: "yes"},
    "debtor": {0: "no", 1: "yes"},
    "tuition": {0: "no", 1: "yes"},
    "displaced": {0: "no", 1: "yes"},
    "daytime_evening": {1: "daytime", 0: "evening"},
    "international": {0: "no", 1: "yes"},
    "special_needs": {0: "no", 1: "yes"},
    "sem1_approved_zero": {True: "0 approved", False: "> 0 approved"},
    "sem2_grade_zero": {True: "grade 0", False: "grade > 0"},
}

# Source column behind each grouping name used in summaries/fairness.
GROUPING_COLUMNS: dict[str, str] = {
    "gender": "Gender",
    "age_band": "age_band",
    "scholarship": "Scholarship holder",
    "debtor": "Debtor",
    "tuition": "Tuition fees up to date",
    "displaced": "Displaced",
    "daytime_evening": "Daytime/evening attendance",
    "international": "International",
    "special_needs": "Educational special needs",
    "marital_pooled": "marital_pooled",
    "nationality_pooled": "nationality_pooled",
    "course": "Course",
    "sem1_approved_zero": "sem1_approved_zero",
    "sem2_grade_zero": "sem2_grade_zero",
}


def level_label(grouping: str, value: object) -> str:
    """Human-readable label for one group level."""
    labels = LEVEL_LABELS.get(grouping)
    if labels is not None and value in labels:
        return str(labels[value])
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


def wilson_ci(k: int, n: int) -> tuple[float, float]:
    """95% Wilson score interval for k successes in n trials."""
    if n <= 0:
        raise ValueError("wilson_ci needs n > 0")
    if k < 0 or k > n:
        raise ValueError("wilson_ci needs 0 <= k <= n")
    p = k / n
    denom = 1 + Z_95**2 / n
    centre = p + Z_95**2 / (2 * n)
    margin = Z_95 * math.sqrt(p * (1 - p) / n + Z_95**2 / (4 * n * n))
    return (centre - margin) / denom, (centre + margin) / denom


def group_rates(df: pd.DataFrame, grouping: str) -> pd.DataFrame:
    """Dropout rate + 95% Wilson CI per level of one grouping.

    The frame must carry a ``dropout`` column (0/1). Levels with
    n < 30 are omitted from the returned frame (plan §0) — the
    caller records the omission; it is never reported as a rate.
    Raises ValueError on an empty frame or an unknown grouping.
    """
    if df.empty:
        raise ValueError("group_rates needs a non-empty frame")
    if grouping not in GROUPING_COLUMNS:
        raise ValueError(f"unknown grouping {grouping!r}")
    col = GROUPING_COLUMNS[grouping]
    rows: list[dict[str, object]] = []
    for value, frame in df.groupby(col, sort=True):
        n = len(frame)
        if n < 30:
            continue
        k = int(frame["dropout"].sum())
        low, high = wilson_ci(k, n)
        rows.append(
            {
                "grouping": grouping,
                "level": level_label(grouping, value),
                "n": n,
                "dropout_rate": k / n,
                "ci_low": low,
                "ci_high": high,
                "dropouts": k,
            }
        )
    return pd.DataFrame(
        rows,
        columns=[
            "grouping",
            "level",
            "n",
            "dropout_rate",
            "ci_low",
            "ci_high",
            "dropouts",
        ],
    )


def chi_square(df: pd.DataFrame, col: str) -> dict[str, float]:
    """Chi-square test of independence: dropout vs one column.

    No Yates correction (the planner's reference values use the
    uncorrected statistic). Returns chi2, p, Cramér's V and the
    smallest expected cell count.
    """
    if df.empty:
        raise ValueError("chi_square needs a non-empty frame")
    table = pd.crosstab(df[col], df["dropout"])
    result = scipy_stats.chi2_contingency(table, correction=False)
    chi2 = float(result.statistic)
    p_value = float(result.pvalue)
    expected = np.asarray(result.expected_freq)
    n = float(table.to_numpy().sum())
    min_dim = min(table.shape) - 1
    cramers_v = float(math.sqrt(chi2 / (n * min_dim))) if min_dim > 0 else 0.0
    return {
        "statistic": chi2,
        "p_value": p_value,
        "effect_size": cramers_v,
        "min_expected": float(expected.min()),
    }


def age_band(age: int) -> str:
    """Age-at-enrolment band: 17–19 / 20–24 / 25–29 / 30+."""
    if age <= 19:
        return "17–19"
    if age <= 24:
        return "20–24"
    if age <= 29:
        return "25–29"
    return "30+"


def marital_pooled(code: int) -> str:
    """Pooled marital status.

    File codes (plan §0, planner-caught trap): 1 single, 2 married,
    3 widower, 4 divorced, 5 facto union, 6 legally separated.
    The thin levels (widower 4 + facto union 25 + legally
    separated 6) pool into "other" (n=35). Code 3 is widower,
    NOT divorced.
    """
    if code == 1:
        return "single"
    if code == 2:
        return "married"
    if code == 4:
        return "divorced"
    return "other"


def nationality_pooled(code: int) -> str:
    """Pooled nationality: 1 Portuguese, anything else non-Portuguese."""
    return "Portuguese" if code == 1 else "non-Portuguese"


def risk_factors(row: pd.Series) -> list[str]:
    """Risk-factor labels whose condition holds on this student's row.

    Descriptive labels on the student's own values, never causal
    claims (plan §3.1). Each fires only when its condition holds.
    """
    factors: list[str] = []
    if int(row["Curricular units 1st sem (approved)"]) == 0:
        factors.append("no_sem1_approved")
    if float(row["Curricular units 2nd sem (grade)"]) == 0:
        factors.append("no_sem2_grade")
    if int(row["Tuition fees up to date"]) == 0:
        factors.append("tuition_not_up_to_date")
    if int(row["Debtor"]) == 1:
        factors.append("debtor")
    if int(row["Age at enrollment"]) >= 25:
        factors.append("age_25_plus")
    if int(row["Scholarship holder"]) == 0:
        factors.append("no_scholarship")
    if int(row["Daytime/evening attendance"]) == 0:
        factors.append("evening_attendance")
    return factors


def risk_band(probability: float) -> str:
    """Risk band for a predicted dropout probability (plan §3.1).

    low < 0.20, medium 0.20–0.50, high > 0.50.
    """
    if probability < 0.20:
        return "low"
    if probability <= 0.50:
        return "medium"
    return "high"
