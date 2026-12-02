"""Day 25 — Student Performance Analytics: descriptive + inferential statistics.

Pure functions only: no file I/O except through explicit arguments.
Every association is reported with its n and a confidence interval;
nothing here makes a causal claim.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from scipy import stats as scipy_stats

# Fixed thresholds from the plan (§3.1). Pass mark on the Portuguese
# 0–20 grade scale; absence bands used by every surface.
PASS_MARK = 10
GRADE_BANDS: list[tuple[int, int, str]] = [
    (0, 9, "Fail"),
    (10, 13, "Pass"),
    (14, 16, "Good"),
    (17, 20, "Excellent"),
]
ABSENCE_BANDS: list[tuple[int, int, str]] = [
    (0, 0, "0"),
    (1, 5, "1–5"),
    (6, 10, "6–10"),
    (11, 20, "11–20"),
    (21, 93, "21+"),
]
AT_RISK_ABSENCES = 10
AT_RISK_G2 = 10
AT_RISK_FAILURES = 2


def grade_band(g3: float) -> str:
    """Grade band for a final grade on the Portuguese 0–20 scale."""
    for low, high, label in GRADE_BANDS:
        if low <= g3 <= high:
            return label
    raise ValueError(f"grade {g3} outside the 0–20 scale")


def absence_band(absences: int) -> str:
    """Absence band label for a count of school absences."""
    for low, high, label in ABSENCE_BANDS:
        if low <= absences <= high:
            return label
    raise ValueError(f"absences {absences} outside the 0–93 range")


def pearson_ci(x: pd.Series, y: pd.Series) -> dict[str, float]:
    """Pearson r with a 95% CI (Fisher z-transform) and two-sided p-value.

    Never report r without n — the returned dict always carries it.
    """
    paired = pd.DataFrame({"x": x, "y": y}).dropna()
    n = len(paired)
    if n < 4:
        raise ValueError("need at least 4 paired observations for a CI")
    r = float(scipy_stats.pearsonr(paired["x"], paired["y"]).statistic)
    p = float(scipy_stats.pearsonr(paired["x"], paired["y"]).pvalue)
    z = float(np.arctanh(np.clip(r, -0.999999, 0.999999)))
    se = 1.0 / float(np.sqrt(n - 3))
    lo = float(np.tanh(z - 1.96 * se))
    hi = float(np.tanh(z + 1.96 * se))
    return {"r": r, "ci_low": lo, "ci_high": hi, "p_value": p, "n": float(n)}


def group_means(df: pd.DataFrame, grouping: str, value: str = "G3") -> pd.DataFrame:
    """Per-level n, mean, 95% CI and pass rate for ``value`` by ``grouping``.

    Every level is retained, however small its n (§0 of the plan — no
    minimum-support rule). A wide CI is honest; hiding a level is not.
    """
    rows: list[dict[str, object]] = []
    for level, group in df.groupby(grouping, sort=True):
        vals = group[value].astype(float)
        n = len(vals)
        mean = float(vals.mean())
        if n > 1:
            sem = float(vals.sem())
            tcrit = float(scipy_stats.t.ppf(0.975, n - 1))
            half = tcrit * sem
        else:
            half = 0.0
        rows.append(
            {
                "level": level,
                "n": n,
                "mean_g3": mean,
                "ci_low": mean - half,
                "ci_high": mean + half,
                "pass_rate": float((group["G3"] >= PASS_MARK).mean()),
            }
        )
    return pd.DataFrame(rows)


def anova(df: pd.DataFrame, grouping: str, value: str = "G3") -> dict[str, float]:
    """One-way ANOVA of ``value`` across ``grouping`` levels, with eta-squared."""
    groups = [g[value].astype(float).to_numpy() for _, g in df.groupby(grouping)]
    result = scipy_stats.f_oneway(*groups)
    grand = float(df[value].astype(float).mean())
    ss_between = float(
        sum(
            len(g) * (float(g[value].astype(float).mean()) - grand) ** 2
            for _, g in df.groupby(grouping)
        )
    )
    ss_total = float(((df[value].astype(float) - grand) ** 2).sum())
    eta_sq = ss_between / ss_total if ss_total > 0 else 0.0
    return {
        "statistic": float(result.statistic),
        "p_value": float(result.pvalue),
        "effect_size": eta_sq,
        "n": float(len(df)),
    }


def kruskal(df: pd.DataFrame, grouping: str, value: str = "G3") -> dict[str, float]:
    """Kruskal–Wallis cross-check for the ANOVA (G3 is skewed by the G3=0 mass)."""
    groups = [g[value].astype(float).to_numpy() for _, g in df.groupby(grouping)]
    result = scipy_stats.kruskal(*groups)
    k = len(groups)
    n = len(df)
    h = float(result.statistic)
    eta_sq = (h - k + 1) / (n - k) if n > k else 0.0
    return {
        "statistic": h,
        "p_value": float(result.pvalue),
        "effect_size": max(eta_sq, 0.0),
        "n": float(n),
    }


def chi_square(df: pd.DataFrame, col: str) -> dict[str, float]:
    """Chi-square test of independence between pass/fail and ``col``.

    Returns Cramér's V and the smallest expected cell count, so a thin
    table is visible instead of silently collapsed.
    """
    table = pd.crosstab(df[col], df["G3"] >= PASS_MARK)
    chi2, p, _dof, expected = scipy_stats.chi2_contingency(table)
    n = float(table.to_numpy().sum())
    r, c = table.shape
    cramers_v = (
        float(np.sqrt(chi2 / (n * min(r - 1, c - 1)))) if min(r - 1, c - 1) > 0 else 0.0
    )
    return {
        "statistic": float(chi2),
        "p_value": float(p),
        "effect_size": cramers_v,
        "min_expected": float(expected.min()),
        "n": n,
    }


def ols(df: pd.DataFrame, features: list[str], target: str = "G3") -> dict[str, Any]:
    """Descriptive OLS of ``target`` on ``features`` (numpy lstsq, no new dep).

    Returns coefficients with standard errors, t-statistics, p-values
    and R². Framed as variance accounted for, not as a prediction system.
    """
    x = df[features].astype(float).to_numpy()
    y = df[target].astype(float).to_numpy()
    n, k = x.shape[0], x.shape[1] + 1
    design = np.column_stack([np.ones(n), x])
    beta, _res, _rank, _sv = np.linalg.lstsq(design, y, rcond=None)
    fitted = design @ beta
    resid = y - fitted
    ss_res = float((resid**2).sum())
    ss_tot = float(((y - y.mean()) ** 2).sum())
    r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else 0.0
    dof = n - k
    sigma2 = ss_res / dof if dof > 0 else 0.0
    cov = sigma2 * np.linalg.inv(design.T @ design)
    se = np.sqrt(np.diag(cov))
    t_stats = beta / se
    p_values = 2.0 * scipy_stats.t.sf(np.abs(t_stats), dof)
    names = ["const"] + list(features)
    coefs = [
        {
            "term": name,
            "coefficient": float(b),
            "std_error": float(s),
            "t_statistic": float(t),
            "p_value": float(p),
        }
        for name, b, s, t, p in zip(names, beta, se, t_stats, p_values)
    ]
    return {"coefficients": coefs, "r_squared": float(r2), "n": float(n)}


def at_risk_flags(row: pd.Series) -> list[str]:
    """Risk-factor names triggered by one subject-record (plan §3.1 rule)."""
    flags: list[str] = []
    if float(row["G3"]) < PASS_MARK:
        flags.append("failed (G3<10)")
    if float(row["G2"]) < AT_RISK_G2 and int(row["absences"]) >= AT_RISK_ABSENCES:
        flags.append("G2<10 with 10+ absences")
    if int(row["failures"]) >= AT_RISK_FAILURES:
        flags.append("2+ past failures")
    return flags


def is_at_risk(row: pd.Series) -> bool:
    """Whether the row triggers any component of the at-risk rule."""
    return len(at_risk_flags(row)) > 0


# Fixed intervention-question templates (plan §3.1). Each fires only
# when its condition holds; the questions are asked, never prescribed.
def intervention_questions(row: pd.Series) -> list[str]:
    """Intervention questions that apply to one flagged subject-record."""
    questions: list[str] = []
    if float(row["G3"]) < PASS_MARK:
        questions.append(
            "This student did not pass — which earlier signal was missed: "
            "G1, G2, or attendance?"
        )
    if float(row["G2"]) < AT_RISK_G2:
        questions.append(
            "Second-period grade is below pass — what changed between "
            "the first and second period?"
        )
    if int(row["failures"]) >= 1:
        questions.append(
            "Past class failures on record — what support followed the " "last failure?"
        )
    if int(row["failures"]) >= AT_RISK_FAILURES:
        questions.append(
            "Two or more past failures — is a repeat year or a structured "
            "catch-up plan under discussion?"
        )
    if int(row["absences"]) >= AT_RISK_ABSENCES:
        questions.append(
            "10+ absences — is the cause known (health, transport, "
            "family) and documented?"
        )
    if int(row["studytime"]) == 1:
        questions.append(
            "Study time under 2 hours a week — what is taking the "
            "student's time after school?"
        )
    if str(row["schoolsup"]) == "no":
        questions.append("No extra educational support in place — has it been offered?")
    if bool(row["g3_zero"]):
        questions.append(
            "Final grade is 0 although the first-period grade is above 0 — "
            "did the student sit the final assessment?"
        )
    if str(row["higher"]) == "no":
        questions.append(
            "Student does not aim for higher education — has anyone asked "
            "what they plan to do next?"
        )
    questions.append("Who owns the follow-up, and by when?")
    return questions
