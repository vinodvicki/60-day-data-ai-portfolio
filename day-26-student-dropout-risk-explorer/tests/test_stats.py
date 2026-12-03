"""Day 26 stats tests: Wilson CIs, chi-square, pooling, risk bands
and risk factors — including the planner-caught marital-code trap."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from src import stats

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"


@pytest.fixture
def students() -> pd.DataFrame:
    """The committed processed students frame."""
    return pd.read_csv(PROCESSED / "students.csv")


def test_wilson_ci_contains_rate_and_shrinks_with_n() -> None:
    """Wilson interval contains the observed rate and narrows with n."""
    low, high = stats.wilson_ci(720, 2868)
    assert low < 720 / 2868 < high
    assert abs(low - 0.2355) < 0.001
    assert abs(high - 0.2672) < 0.001
    small = stats.wilson_ci(10, 40)
    large = stats.wilson_ci(250, 1000)
    assert (small[1] - small[0]) > (large[1] - large[0])
    with pytest.raises(ValueError):
        stats.wilson_ci(1, 0)


def test_group_rates_gender(students: pd.DataFrame) -> None:
    """Gender dropout rates match the probed values, with n beside them."""
    rates = stats.group_rates(students, "gender")
    assert list(rates["level"]) == ["female", "male"]
    female = rates[rates["level"] == "female"].iloc[0]
    male = rates[rates["level"] == "male"].iloc[0]
    assert int(female["n"]) == 2868
    assert abs(float(female["dropout_rate"]) - 0.2510) < 0.001
    assert int(male["n"]) == 1556
    assert abs(float(male["dropout_rate"]) - 0.4505) < 0.001


def test_group_rates_omits_thin_levels(students: pd.DataFrame) -> None:
    """Course 33 (n=12) never appears as a rate; 16 courses remain."""
    rates = stats.group_rates(students, "course")
    assert len(rates) == 16
    assert "33" not in {str(level) for level in rates["level"]}
    with pytest.raises(ValueError):
        stats.group_rates(students.iloc[0:0], "gender")
    with pytest.raises(ValueError):
        stats.group_rates(students, "not_a_grouping")


def test_chi_square_tuition_and_nonfindings(students: pd.DataFrame) -> None:
    """Tuition χ² ≈ 814.8, V ≈ 0.429; international and special needs
    are not significant (p ≈ 0.49 and ≈ 0.85) and are reported, not hidden."""
    tuition = stats.chi_square(students, "Tuition fees up to date")
    assert abs(tuition["statistic"] - 814.76) < 0.1
    assert abs(tuition["effect_size"] - 0.429) < 0.01
    assert tuition["p_value"] < 1e-100
    international = stats.chi_square(students, "International")
    assert abs(international["p_value"] - 0.49) < 0.02
    assert abs(international["effect_size"] - 0.010) < 0.01
    special = stats.chi_square(students, "Educational special needs")
    assert abs(special["p_value"] - 0.85) < 0.02
    assert abs(special["min_expected"] - 16.4) < 0.1
    with pytest.raises(ValueError):
        stats.chi_square(students.iloc[0:0], "Gender")


def test_age_band_boundaries() -> None:
    """Age bands split at 19/20, 24/25, 29/30."""
    assert stats.age_band(17) == "17–19"
    assert stats.age_band(19) == "17–19"
    assert stats.age_band(20) == "20–24"
    assert stats.age_band(24) == "20–24"
    assert stats.age_band(25) == "25–29"
    assert stats.age_band(29) == "25–29"
    assert stats.age_band(30) == "30+"
    assert stats.age_band(70) == "30+"


def test_marital_pooling_trap() -> None:
    """Code 3 is widower (pooled to 'other'), NOT divorced; code 4 is
    divorced. A 1/2/3 mapping would mislabel 4 widowers as divorced
    and 91 divorced students as 'other'."""
    assert stats.marital_pooled(1) == "single"
    assert stats.marital_pooled(2) == "married"
    assert stats.marital_pooled(3) == "other"
    assert stats.marital_pooled(4) == "divorced"
    assert stats.marital_pooled(5) == "other"
    assert stats.marital_pooled(6) == "other"


def test_nationality_pooling() -> None:
    """Code 1 is Portuguese; every other code is non-Portuguese."""
    assert stats.nationality_pooled(1) == "Portuguese"
    assert stats.nationality_pooled(41) == "non-Portuguese"
    assert stats.nationality_pooled(6) == "non-Portuguese"


def test_risk_band_boundaries() -> None:
    """low < 0.20, medium 0.20–0.50, high > 0.50."""
    assert stats.risk_band(0.0) == "low"
    assert stats.risk_band(0.199) == "low"
    assert stats.risk_band(0.20) == "medium"
    assert stats.risk_band(0.50) == "medium"
    assert stats.risk_band(0.501) == "high"
    assert stats.risk_band(1.0) == "high"


def test_risk_factors_fire_only_on_their_condition() -> None:
    """Each factor fires only when its condition holds on the row."""
    base = {
        "Curricular units 1st sem (approved)": 3,
        "Curricular units 2nd sem (grade)": 12.5,
        "Tuition fees up to date": 1,
        "Debtor": 0,
        "Age at enrollment": 20,
        "Scholarship holder": 1,
        "Daytime/evening attendance": 1,
    }
    assert stats.risk_factors(pd.Series(base)) == []
    all_bad = dict(base)
    all_bad.update(
        {
            "Curricular units 1st sem (approved)": 0,
            "Curricular units 2nd sem (grade)": 0,
            "Tuition fees up to date": 0,
            "Debtor": 1,
            "Age at enrollment": 25,
            "Scholarship holder": 0,
            "Daytime/evening attendance": 0,
        }
    )
    assert stats.risk_factors(pd.Series(all_bad)) == [
        "no_sem1_approved",
        "no_sem2_grade",
        "tuition_not_up_to_date",
        "debtor",
        "age_25_plus",
        "no_scholarship",
        "evening_attendance",
    ]
    one_bad = dict(base)
    one_bad["Age at enrollment"] = 24
    assert stats.risk_factors(pd.Series(one_bad)) == []
    one_bad["Age at enrollment"] = 25
    assert stats.risk_factors(pd.Series(one_bad)) == ["age_25_plus"]
