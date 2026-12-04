"""Day 27 — Education Inequality Dashboard: statistics helpers.

Pure functions; no I/O except through explicit arguments. Every rate
is reported with its n. District means are always cohort-weighted,
never unweighted means of rates. No rate is ever returned for a group
level with n < 30 (plan §0 thin-cell rules D2/D4/D5): such a level is
dropped from the returned frame, never silently reported.
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np
import pandas as pd
from scipy import stats as scipy_stats

Z_95 = 1.96

PANEL_COLUMNS: list[str] = [
    "state",
    "leaid",
    "district_name",
    "year",
    "enrollment",
    "funding_per_pupil",
    "revenue_per_pupil",
    "instruction_share_pct",
    "local_share_pct",
    "state_share_pct",
    "federal_share_pct",
    "grad_rate_pct",
    "cohort_num",
    "poverty_rate_pct",
    "econ_gap_pct",
    "econ_cohort_num",
    "race_gap_pct",
    "race_slices_n",
    "funding_quintile",
    "poverty_band",
]


def clean_finance_value(v: float | None) -> float | None:
    """NCES sentinel (-1/-2/-9, i.e. any negative value) -> None."""
    if v is None:
        return None
    try:
        value = float(v)
    except (TypeError, ValueError):
        return None
    if math.isnan(value) or value < 0:
        return None
    return value


def poverty_band(rate: float) -> str:
    """Child-poverty band: Low < 10, Medium 10-20, High > 20."""
    if rate < 10:
        return "Low"
    if rate <= 20:
        return "Medium"
    return "High"


def wilson_ci(k: int, n: int) -> tuple[float, float]:
    """95% Wilson score interval for k successes in n trials (proportions)."""
    if n <= 0:
        raise ValueError("wilson_ci needs n > 0")
    if k < 0 or k > n:
        raise ValueError("wilson_ci needs 0 <= k <= n")
    p = k / n
    denom = 1 + Z_95**2 / n
    centre = p + Z_95**2 / (2 * n)
    margin = Z_95 * math.sqrt(p * (1 - p) / n + Z_95**2 / (4 * n * n))
    return (centre - margin) / denom, (centre + margin) / denom


def cohort_weighted_rate(df: pd.DataFrame) -> tuple[float, float, float]:
    """Cohort-weighted graduation rate + Wilson 95% CI (percent units).

    Rate = sum(rate_i * cohort_i) / sum(cohort_i); the Wilson interval
    is computed on k = round(rate * total_cohort / 100), n = total_cohort.
    """
    if df.empty:
        raise ValueError("cohort_weighted_rate needs a non-empty frame")
    rates = pd.to_numeric(df["grad_rate_pct"], errors="coerce")
    cohorts = pd.to_numeric(df["cohort_num"], errors="coerce")
    mask = rates.notna() & cohorts.notna() & (cohorts > 0)
    if not mask.any():
        raise ValueError("cohort_weighted_rate needs rows with rate and cohort")
    total_cohort = int(cohorts[mask].sum())
    rate = float((rates[mask] * cohorts[mask]).sum() / total_cohort)
    k = round(rate * total_cohort / 100.0)
    k = max(0, min(total_cohort, k))
    low, high = wilson_ci(k, total_cohort)
    return rate, 100.0 * low, 100.0 * high


def pearson_r(x: pd.Series, y: pd.Series) -> tuple[float, float]:
    """Pearson r and two-sided p-value on paired non-null values."""
    frame = pd.DataFrame(
        {"x": pd.to_numeric(x, errors="coerce"), "y": pd.to_numeric(y, errors="coerce")}
    ).dropna()
    if len(frame) < 3:
        raise ValueError("pearson_r needs at least 3 paired values")
    result = scipy_stats.pearsonr(frame["x"], frame["y"])
    return float(result.statistic), float(result.pvalue)


def demeaned_r(df: pd.DataFrame, x: str, y: str, group: str) -> tuple[float, float]:
    """Within-group demeaned Pearson r (both variables demeaned by group mean)."""
    if df.empty:
        raise ValueError("demeaned_r needs a non-empty frame")
    frame = df[[x, y, group]].copy()
    frame[x] = pd.to_numeric(frame[x], errors="coerce")
    frame[y] = pd.to_numeric(frame[y], errors="coerce")
    frame = frame.dropna()
    if len(frame) < 3:
        raise ValueError("demeaned_r needs at least 3 paired values")
    frame[x] = frame[x] - frame.groupby(group)[x].transform("mean")
    frame[y] = frame[y] - frame.groupby(group)[y].transform("mean")
    return pearson_r(frame[x], frame[y])


def funding_quintile(s: pd.Series) -> pd.Series:
    """Q1 (lowest) .. Q5 (highest) funding quintile within one state-year.

    Rank-based so ties are broken deterministically (sorted by value,
    then by index order) and every quintile is populated. Raises on
    n < 30 — rule D2 is enforced by the caller, never silently pooled
    here.
    """
    values = pd.to_numeric(s, errors="coerce")
    if len(values) < 30:
        raise ValueError("funding_quintile needs n >= 30 (rule D2)")
    if values.isna().any():
        raise ValueError("funding_quintile needs no missing values")
    order = values.sort_values(kind="stable")
    n = len(order)
    ranks = pd.Series(np.arange(n), index=order.index)
    quintiles = (ranks * 5 // n) + 1
    return quintiles.map(lambda q: f"Q{int(q)}").reindex(s.index)


def ttest_two_sample(a: pd.Series, b: pd.Series) -> dict[str, float]:
    """Welch two-sample t-test: t, p, mean difference, 95% CI of the difference."""
    a_vals = pd.to_numeric(a, errors="coerce").dropna().to_numpy(dtype=float)
    b_vals = pd.to_numeric(b, errors="coerce").dropna().to_numpy(dtype=float)
    if len(a_vals) < 2 or len(b_vals) < 2:
        raise ValueError("ttest_two_sample needs at least 2 values per group")
    result = scipy_stats.ttest_ind(a_vals, b_vals, equal_var=False)
    diff = float(a_vals.mean() - b_vals.mean())
    se = math.sqrt(a_vals.var(ddof=1) / len(a_vals) + b_vals.var(ddof=1) / len(b_vals))
    # Welch-Satterthwaite degrees of freedom.
    v1 = a_vals.var(ddof=1) / len(a_vals)
    v2 = b_vals.var(ddof=1) / len(b_vals)
    dof = (v1 + v2) ** 2 / (v1**2 / (len(a_vals) - 1) + v2**2 / (len(b_vals) - 1))
    crit = float(scipy_stats.t.ppf(0.975, dof))
    return {
        "statistic": float(result.statistic),
        "p_value": float(result.pvalue),
        "effect_size": diff,
        "ci_low": diff - crit * se,
        "ci_high": diff + crit * se,
        "n": float(len(a_vals) + len(b_vals)),
    }


def ttest_one_sample(x: pd.Series) -> dict[str, float]:
    """One-sample t-test against 0: t, p, mean, 95% CI of the mean."""
    vals = pd.to_numeric(x, errors="coerce").dropna().to_numpy(dtype=float)
    if len(vals) < 2:
        raise ValueError("ttest_one_sample needs at least 2 values")
    result = scipy_stats.ttest_1samp(vals, 0.0)
    mean = float(vals.mean())
    se = float(vals.std(ddof=1) / math.sqrt(len(vals)))
    crit = float(scipy_stats.t.ppf(0.975, len(vals) - 1))
    return {
        "statistic": float(result.statistic),
        "p_value": float(result.pvalue),
        "effect_size": mean,
        "ci_low": mean - crit * se,
        "ci_high": mean + crit * se,
        "n": float(len(vals)),
    }


def ols_fit(df: pd.DataFrame) -> Any:
    """Cohort-weighted OLS with HC1 robust SEs and state + year fixed effects.

    grad_rate_pct ~ funding_per_pupil_1000 + poverty_rate_pct +
    log(enrollment) + C(state) + C(year), weights = cohort_num.
    Returns the fitted statsmodels results object.
    """
    import statsmodels.formula.api as smf

    frame = df.copy()
    frame["funding_per_pupil_1000"] = frame["funding_per_pupil"] / 1000.0
    frame["log_enrollment"] = np.log(frame["enrollment"].astype(float))
    model = smf.wls(
        "grad_rate_pct ~ funding_per_pupil_1000 + poverty_rate_pct "
        "+ log_enrollment + C(state) + C(year)",
        data=frame,
        weights=frame["cohort_num"].astype(float),
    )
    return model.fit(cov_type="HC1")
