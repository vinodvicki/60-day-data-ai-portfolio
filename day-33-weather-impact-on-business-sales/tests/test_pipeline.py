"""Pipeline tests — parsing, anomalies, association correctness."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src import data_pipeline as dp


def test_parse_nclimdiv_state_keeps_element_and_drops_others(
    nclimdiv_state_sample: dict[str, Path],
) -> None:
    frame = dp.parse_nclimdiv_state(nclimdiv_state_sample["tmax"], "27")
    # Two element-27 rows (110 + 004, 2020); the element-02 row is dropped.
    assert len(frame) == 2
    assert sorted(frame["area"].tolist()) == ["004", "110"]
    assert (frame["year"] == 2020).all()
    assert list(frame.columns[:3]) == ["area", "year", "m01"]


def test_parse_nclimdiv_state_missing_values_become_nan(
    nclimdiv_state_sample: dict[str, Path],
) -> None:
    tmax = dp.parse_nclimdiv_state(nclimdiv_state_sample["tmax"], "27")
    row_110 = tmax[tmax["area"] == "110"].iloc[0]
    assert row_110["m01"] == 60.0
    assert np.isnan(row_110["m12"])  # -99.90 -> NaN
    pcpn = dp.parse_nclimdiv_state(nclimdiv_state_sample["pcpn"], "01")
    row_p = pcpn[pcpn["area"] == "110"].iloc[0]
    assert row_p["m01"] == 2.0
    assert np.isnan(row_p["m03"])  # -9.99 -> NaN


def test_parse_nclimdiv_state_year_from_chars_7_to_10(
    nclimdiv_state_sample: dict[str, Path],
) -> None:
    frame = dp.parse_nclimdiv_state(nclimdiv_state_sample["tmax"], "27")
    assert frame["year"].tolist() == [2020, 2020]
    # The state layout puts the element at chars 5-6: a county-layout
    # parse would have read the year as 7202 or similar.
    assert not (frame["year"] > 2100).any()


def test_parse_nclimdiv_state_rejects_bad_year(tmp_path: Path) -> None:
    bad = tmp_path / "bad"
    bad.write_text("110027ABCD  60.00  60.00\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Non-4-digit year"):
        dp.parse_nclimdiv_state(bad, "27")


def test_compute_anomalies_against_hand_computed_normals(
    monthly_frame: pd.DataFrame, normals_frame: pd.DataFrame
) -> None:
    result = dp.compute_anomalies(monthly_frame, normals_frame)
    jan_110 = result[
        (result["area"] == "110") & (result["year_month"] == "2022-01")
    ].iloc[0]
    # tmax 58.0 vs normal 60.0 -> anomaly -2.0; pcpn 2.0 vs 2.0 -> 0.0.
    assert jan_110["tmax_anomaly"] == -2.0
    assert jan_110["pcpn_anomaly"] == 0.0
    # YoY change is NaN for the first 12 months of each area.
    assert np.isnan(jan_110["tmax_yoy"])
    jan_2023 = result[
        (result["area"] == "110") & (result["year_month"] == "2023-01")
    ].iloc[0]
    # 2023-01 tmax anomaly -2.0, 2022-01 -2.0 -> YoY change 0.0.
    assert jan_2023["tmax_yoy"] == 0.0


def test_pearson_ci_against_hand_computed_r(
    known_correlation_frame: pd.DataFrame,
) -> None:
    r, lo, hi, n = dp.pearson_ci(
        known_correlation_frame["x"], known_correlation_frame["y"]
    )
    assert n == 4
    assert r == pytest.approx(0.8, abs=1e-9)
    # Fisher z: arctanh(0.8) = 1.0986, SE = 1/sqrt(1) = 1.0.
    assert lo == pytest.approx(-0.696, abs=0.01)
    assert hi == pytest.approx(0.996, abs=0.01)


def test_pearson_ci_small_n_has_no_ci() -> None:
    r, lo, hi, n = dp.pearson_ci(pd.Series([1.0, 2.0]), pd.Series([1.0, 2.0]))
    assert n == 2
    assert r == pytest.approx(1.0)
    assert np.isnan(lo) and np.isnan(hi)


def test_spearman_rho_perfectly_monotonic() -> None:
    assert dp.spearman_rho(
        pd.Series([1.0, 2.0, 3.0]), pd.Series([10.0, 20.0, 30.0])
    ) == pytest.approx(1.0)
    assert dp.spearman_rho(
        pd.Series([1.0, 2.0, 3.0]), pd.Series([30.0, 20.0, 10.0])
    ) == pytest.approx(-1.0)


def test_lag_correlations_convention_signal_at_lag_minus_1(
    pair_frame: pd.DataFrame,
) -> None:
    lagged = dp.lag_correlations(pair_frame, "tmax_anomaly", "sales")
    by_lag = {int(row["lag"]): float(row["r"]) for _, row in lagged.iterrows()}
    # sales[t] = weather[t-1]: lag -1 (weather leads) is a perfect fit.
    assert by_lag[-1] == pytest.approx(1.0, abs=1e-9)
    # Lag +1 is the placebo direction (sales leading weather): not perfect.
    assert by_lag[1] < 0.99
    assert by_lag[0] < 0.99


def test_flag_comparison_hand_computed() -> None:
    frame = pd.DataFrame(
        {
            "year_month": [f"2022-{m:02d}" for m in range(1, 6)],
            "sales": [10.0, 12.0, 4.0, 6.0, 8.0],
            "hot": [True, True, False, False, False],
            "pandemic": [False] * 5,
        }
    )
    comp = dp.flag_comparison(frame, "hot", "sales")
    # mean flagged 11.0, mean unflagged 6.0, diff 5.0.
    assert comp["mean_flagged"] == pytest.approx(11.0)
    assert comp["mean_unflagged"] == pytest.approx(6.0)
    assert comp["diff"] == pytest.approx(5.0)
    # Welch CI: se = sqrt(2/2 + 4/3) = 1.5275; 5 +/- 1.96*1.5275.
    assert comp["ci_low"] == pytest.approx(2.006, abs=0.01)
    assert comp["ci_high"] == pytest.approx(7.994, abs=0.01)
    assert comp["n_flagged"] == 2.0


def test_join_pair_drops_missing_month_and_flags_pandemic(
    monthly_frame: pd.DataFrame,
) -> None:
    weather = monthly_frame[monthly_frame["area"] == "110"].copy()
    # Sales cover 2022-01 – 2022-06 except 2022-03 (missing on the sales
    # side); add a 2020-01 pandemic month with sales.
    sales = pd.DataFrame(
        {
            "year_month": [
                "2020-01",
                "2022-01",
                "2022-02",
                "2022-04",
                "2022-05",
                "2022-06",
            ],
            "sales": [1.0, 0.5, 0.6, 0.7, 0.8, 0.9],
        }
    )
    weather_2020 = pd.DataFrame(
        {
            "area": ["110"],
            "year_month": ["2020-01"],
            "tmax": [55.0],
            "pcpn": [2.0],
            "tmax_anomaly": [1.0],
            "pcpn_anomaly": [0.0],
            "tmax_yoy": [1.0],
            "pcpn_yoy": [0.0],
        }
    )
    weather = pd.concat([weather_2020, weather], ignore_index=True)
    joined = dp.join_pair(weather, sales, "110")
    assert "2022-03" not in joined["year_month"].tolist()
    assert len(joined) == 6
    pandemic_row = joined[joined["year_month"] == "2020-01"].iloc[0]
    assert bool(pandemic_row["pandemic"]) is True
    assert bool(joined[joined["year_month"] == "2022-01"].iloc[0]["pandemic"]) is False


def test_seasonal_naive_baseline_hand_computed() -> None:
    months = [f"2022-{m:02d}" for m in range(1, 13)] + [
        f"2023-{m:02d}" for m in range(1, 13)
    ]
    sales = [0.0] * 12 + [float(v) for v in range(1, 13)]
    frame = pd.DataFrame(
        {
            "year_month": months,
            "sales": sales,
            "pandemic": [False] * 24,
        }
    )
    result = dp.seasonal_naive_baseline(frame, "sales")
    # Naive forecast = same month last year (0.0); errors 1..12.
    assert result["mae_naive"] == pytest.approx(6.5, abs=1e-9)
    assert result["rmse_naive"] == pytest.approx(7.359, abs=0.01)
    # No-change reference (forecast 0) is identical here by construction.
    assert result["mae_nochange"] == pytest.approx(6.5, abs=1e-9)
    assert result["n"] == 12.0


def test_seasonal_naive_baseline_zero_forecast() -> None:
    months = [f"2022-{m:02d}" for m in range(1, 13)]
    frame = pd.DataFrame(
        {
            "year_month": months,
            "sales": [2.0] * 12,
            "pandemic": [False] * 12,
        }
    )
    result = dp.seasonal_naive_baseline(frame, "sales", zero_forecast=True)
    assert result["mae_naive"] == pytest.approx(2.0)
    assert result["rmse_naive"] == pytest.approx(2.0)


def test_generate_synthetic_deterministic_and_in_range() -> None:
    first = dp.generate_synthetic()
    second = dp.generate_synthetic()
    pd.testing.assert_frame_equal(first, second)
    assert len(first) == 92
    assert first["year_month"].iloc[0] == "2019-01"
    assert first["year_month"].iloc[-1] == "2026-08"
    # Brief parameters: tmax anomaly sd ~2.5, sales clipped to -15..+15.
    assert abs(float(first["tmax_anomaly"].std(ddof=1)) - 2.5) < 1.0
    assert first["sales"].min() >= -15.0
    assert first["sales"].max() <= 15.0
    assert first["sales"].mean() > 0.0  # 2.0 intercept + slope term


def test_build_association_summary_never_pools_pairs(
    pair_frame: pd.DataFrame,
) -> None:
    # A second, shorter pair stands in for California (24 months).
    california = pair_frame.iloc[:24].copy()
    national = pair_frame.copy()
    # Give the California stand-in a different n by trimming months.
    california = pair_frame.iloc[4:].copy()
    summary = dp.build_association_summary(national, california)
    assert set(summary["pair"].unique()) <= {"national", "california"}
    n_nat = summary[
        (summary["pair"] == "national")
        & (summary["kind"] == "correlation")
        & (summary["lag"] == 0)
    ]["n"].unique()
    n_cal = summary[
        (summary["pair"] == "california")
        & (summary["kind"] == "correlation")
        & (summary["lag"] == 0)
    ]["n"].unique()
    assert len(n_nat) > 0 and len(n_cal) > 0
    assert set(n_nat) != set(n_cal)
    # Decision rows exist for both pairs.
    decisions = summary[summary["kind"] == "decision"]
    assert set(decisions["pair"].tolist()) == {"national", "california"}


def test_build_extreme_months_counts(pair_frame: pd.DataFrame) -> None:
    extreme = dp.build_extreme_months(pair_frame, pair_frame)
    # 10 hottest + 10 coldest + 10 wettest per pair = 30 rows per pair.
    assert len(extreme) == 60
    assert set(extreme["rank_type"].unique()) == {
        "hottest",
        "coldest",
        "wettest",
    }
    hottest = extreme[
        (extreme["pair"] == "national") & (extreme["rank_type"] == "hottest")
    ].sort_values("rank")
    assert hottest.iloc[0]["tmax_anomaly"] == 5.0
    assert hottest.iloc[0]["rank"] == 1
    # Regression (Day 33 CI #439): exact ties on the 2-decimal sort key
    # must not make the top 10 depend on input row order. California
    # coldest has two months at -3.4 F straddling the rank-10 cut
    # (2023-01 in, 2024-03 out), and the national wettest top 10 holds
    # three months at 1.01 in. Reversed input must reproduce the
    # committed table exactly (proven to differ before the tie-break).
    root = Path(__file__).resolve().parents[1]
    national = pd.read_csv(root / "data" / "processed" / "national_pair.csv")
    california = pd.read_csv(root / "data" / "processed" / "california_pair.csv")
    expected = pd.read_csv(root / "data" / "processed" / "extreme_months.csv")
    shuffled = dp.build_extreme_months(
        national.iloc[::-1].reset_index(drop=True),
        california.iloc[::-1].reset_index(drop=True),
    )
    pd.testing.assert_frame_equal(shuffled, expected)


def test_empty_pair_does_not_crash_ex_pandemic_paths(
    pair_frame: pd.DataFrame,
) -> None:
    """Regression: synthetic mode leaves the national pair empty, and
    boolean-masking an empty object-dtype pandemic column used to drop
    every column (KeyError: 'weather'). Empty pairs must yield NaN rows,
    not a crash."""
    empty = pd.DataFrame(columns=list(pair_frame.columns))
    lagged = dp.lag_correlations(empty, "tmax_anomaly", "sales", ex_pandemic=True)
    assert len(lagged) == 5
    assert (lagged["n"] == 0).all()
    comp = dp.flag_comparison(empty, "hot", "sales", ex_pandemic=True)
    assert comp["n_flagged"] == 0.0
    summary = dp.build_association_summary(empty, pair_frame)
    assert set(summary["pair"].unique()) <= {"national", "california"}
    decisions = summary[summary["kind"] == "decision"]
    assert all(
        "no weather signal strong enough to plan on" in str(v)
        for v in decisions["verdict"]
    )
