"""Day 25 stats tests: correlations, group means, ANOVA, chi-square,
OLS, grade/absence bands, at-risk rule and question templates.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src import stats

PROCESSED = Path(__file__).resolve().parents[1] / "data" / "processed"


@pytest.fixture(scope="module")
def students() -> pd.DataFrame:
    """Committed processed students (1,044 subject-records)."""
    return pd.read_csv(PROCESSED / "students.csv")


def test_pearson_g2_matches_probe(students: pd.DataFrame) -> None:
    """Combined G2–G3 r ≈ 0.911 with a tight CI; absences ≈ −0.046, n.s."""
    g2 = stats.pearson_ci(students["G2"], students["G3"])
    assert abs(g2["r"] - 0.9107) < 0.001
    assert g2["ci_low"] > 0.89 and g2["ci_high"] < 0.93
    assert g2["p_value"] < 1e-100
    assert g2["n"] == 1044
    absences = stats.pearson_ci(students["absences"], students["G3"])
    assert abs(absences["r"] - (-0.0457)) < 0.001
    assert absences["p_value"] > 0.05  # not significant — the honest finding
    assert absences["ci_low"] < 0 < absences["ci_high"]


def test_pearson_ci_widens_with_smaller_n() -> None:
    """Fisher-z CI width shrinks as n grows (sanity of the construction)."""
    rng = np.random.default_rng(0)
    x = rng.normal(size=1000)
    y = 0.5 * x + rng.normal(size=1000)
    small = stats.pearson_ci(pd.Series(x[:30]), pd.Series(y[:30]))
    big = stats.pearson_ci(pd.Series(x), pd.Series(y))
    assert (small["ci_high"] - small["ci_low"]) > (big["ci_high"] - big["ci_low"])


def test_pearson_ci_needs_n4() -> None:
    """Fewer than 4 paired observations raises, instead of a bogus CI."""
    with pytest.raises(ValueError, match="at least 4"):
        stats.pearson_ci(pd.Series([1, 2, 3]), pd.Series([1, 2, 3]))


def test_group_means_failures_gradient(students: pd.DataFrame) -> None:
    """Mean G3 falls monotonically with past failures: 12.06 → 6.80."""
    means = stats.group_means(students, "failures")
    by_level = {int(r["level"]): float(r["mean_g3"]) for _, r in means.iterrows()}
    assert abs(by_level[0] - 12.055) < 0.01
    assert abs(by_level[1] - 8.425) < 0.01
    assert abs(by_level[2] - 7.485) < 0.01
    assert abs(by_level[3] - 6.800) < 0.01
    assert by_level[0] > by_level[1] > by_level[2] > by_level[3]
    row0 = means[means["level"] == 0].iloc[0]
    assert int(row0["n"]) == 861
    assert float(row0["ci_low"]) < float(row0["mean_g3"]) < float(row0["ci_high"])


def test_group_means_keeps_small_levels(students: pd.DataFrame) -> None:
    """No level is dropped for being small (plan §0): absences 21+ stays, n=23."""
    means = stats.group_means(students, "abs_band")
    assert set(means["level"]) == {"0", "1–5", "6–10", "11–20", "21+"}
    small = means[means["level"] == "21+"].iloc[0]
    assert int(small["n"]) == 23
    # Wide CI for the small cell — honest, not hidden.
    assert float(small["ci_high"]) - float(small["ci_low"]) > 2.0


def test_anova_values(students: pd.DataFrame) -> None:
    """ANOVA matches the planner's recomputation: failures F≈68.4, eta²≈0.165."""
    failures = stats.anova(students, "failures")
    assert abs(failures["statistic"] - 68.43) < 0.05
    assert failures["p_value"] < 1e-30
    assert abs(failures["effect_size"] - 0.1648) < 0.001
    study = stats.anova(students, "studytime")
    assert abs(study["statistic"] - 10.37) < 0.05
    assert abs(study["effect_size"] - 0.0291) < 0.001
    # Kruskal–Wallis agrees in direction (both highly significant).
    kw = stats.kruskal(students, "failures")
    assert kw["p_value"] < 1e-30
    assert kw["effect_size"] > 0.1


def test_chi_square_values(students: pd.DataFrame) -> None:
    """schoolsup is NOT significant (selection, not treatment); higher is."""
    sup = stats.chi_square(students, "schoolsup")
    assert abs(sup["statistic"] - 1.01) < 0.05
    assert sup["p_value"] > 0.05
    assert sup["min_expected"] > 5
    higher = stats.chi_square(students, "higher")
    assert abs(higher["statistic"] - 47.94) < 0.05
    assert higher["p_value"] < 1e-10
    assert higher["min_expected"] > 5
    assert 0 <= higher["effect_size"] <= 1  # Cramér's V in [0, 1]


def test_ols_values(students: pd.DataFrame) -> None:
    """OLS: R² ≈ 0.835, G2 coefficient ≈ 0.96, absences ≈ 0.02 (tiny)."""
    res = stats.ols(students, ["G1", "G2", "studytime", "absences", "failures"])
    assert abs(float(res["r_squared"]) - 0.8354) < 0.001
    coefs = {str(c["term"]): c for c in res["coefficients"]}
    assert abs(float(coefs["G2"]["coefficient"]) - 0.958) < 0.005
    assert abs(float(coefs["G1"]["coefficient"]) - 0.129) < 0.005
    assert abs(float(coefs["failures"]["coefficient"]) - (-0.263)) < 0.005
    assert abs(float(coefs["absences"]["coefficient"]) - 0.025) < 0.005
    # G2 is highly significant; studytime is not (p > 0.05) once G1/G2 are in.
    assert float(coefs["G2"]["p_value"]) < 1e-100
    assert float(coefs["studytime"]["p_value"]) > 0.05


def test_grade_band_boundaries() -> None:
    """Grade bands: 9 Fail, 10 Pass, 13 Pass, 14 Good, 16 Good, 17 Excellent, 20 Excellent."""
    assert stats.grade_band(0) == "Fail"
    assert stats.grade_band(9) == "Fail"
    assert stats.grade_band(10) == "Pass"
    assert stats.grade_band(13) == "Pass"
    assert stats.grade_band(14) == "Good"
    assert stats.grade_band(16) == "Good"
    assert stats.grade_band(17) == "Excellent"
    assert stats.grade_band(20) == "Excellent"
    with pytest.raises(ValueError):
        stats.grade_band(21)


def test_absence_band_boundaries() -> None:
    """Absence bands: 0, 1–5, 6–10, 11–20, 21+ (75 lands in 21+)."""
    assert stats.absence_band(0) == "0"
    assert stats.absence_band(5) == "1–5"
    assert stats.absence_band(6) == "6–10"
    assert stats.absence_band(10) == "6–10"
    assert stats.absence_band(11) == "11–20"
    assert stats.absence_band(20) == "11–20"
    assert stats.absence_band(21) == "21+"
    assert stats.absence_band(75) == "21+"


def test_at_risk_rule_components_fire_independently(
    tiny_students: pd.DataFrame,
) -> None:
    """Each component of the rule fires on its own row (fixture rows 3 and 5)."""
    frame = tiny_students.copy()
    frame["g3_zero"] = frame["G3"] == 0
    flags = frame.apply(stats.at_risk_flags, axis=1)
    # Row 2 (index 2): failed + G2<10 with 22 absences + 2 failures — all three.
    assert set(flags.iloc[2]) == {
        "failed (G3<10)",
        "G2<10 with 10+ absences",
        "2+ past failures",
    }
    # Row 0: passes, G2 fine, no failures — no flags.
    assert flags.iloc[0] == []
    # Row 5 (index 5): failed only.
    assert flags.iloc[5] == ["failed (G3<10)"]
    assert stats.is_at_risk(frame.iloc[2]) is True
    assert stats.is_at_risk(frame.iloc[0]) is False


def test_intervention_questions_fire_only_on_condition(
    tiny_students: pd.DataFrame,
) -> None:
    """Question templates fire only when their condition holds."""
    frame = tiny_students.copy()
    frame["g3_zero"] = frame["G3"] == 0
    row = frame.iloc[4]  # G3=0, failures=3, absences=30, studytime=1, no support
    questions = stats.intervention_questions(row)
    text = " ".join(questions)
    assert "did the student sit the final assessment" in text
    assert "Two or more past failures" in text
    assert "10+ absences" in text
    assert "under 2 hours a week" in text
    assert "No extra educational support" in text
    assert "Who owns the follow-up" in text
    # A passing student with no extra support gets the schoolsup question
    # plus the closing question — and nothing else.
    good = frame.iloc[0]
    assert stats.intervention_questions(good) == [
        "No extra educational support in place — has it been offered?",
        "Who owns the follow-up, and by when?",
    ]


def test_summaries_csv_matches_group_means(students: pd.DataFrame) -> None:
    """summaries.csv agrees with a fresh group_means computation."""
    summaries = pd.read_csv(PROCESSED / "summaries.csv")
    combined = summaries[
        (summaries["grouping"] == "failures") & (summaries["subject"] == "Combined")
    ]
    fresh = stats.group_means(students, "failures")
    for _, row in fresh.iterrows():
        match = combined[combined["level"].astype(str) == str(int(row["level"]))]
        assert len(match) == 1
        assert abs(float(match.iloc[0]["mean_g3"]) - float(row["mean_g3"])) < 1e-6
