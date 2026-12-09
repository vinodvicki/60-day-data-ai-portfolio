"""Tests for src/data_pipeline.py — parsing + index correctness."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from src.data_pipeline import (
    build_exposure,
    build_state_summary,
    build_summer_annual,
    build_top20,
    build_vulnerability,
    compute_exposure_score,
    compute_hri,
    generate_synthetic,
    generate_synthetic_annual,
    join_and_index,
    parse_nclimdiv,
)


def test_parse_keeps_element_27_and_drops_other_elements(
    nclimdiv_sample_text: Path,
) -> None:
    frame = parse_nclimdiv(nclimdiv_sample_text, element="27")
    assert len(frame) == 3
    assert set(frame["fips"]) == {"01001", "04027"}
    assert set(frame["year"]) == {1995, 1996}


def test_parse_tmpc_element_02(nclimdiv_sample_text: Path) -> None:
    frame = parse_nclimdiv(nclimdiv_sample_text, element="02")
    assert len(frame) == 1
    assert frame.iloc[0]["fips"] == "01001"
    assert frame.iloc[0]["m01"] == 70.0


def test_parse_missing_value_becomes_nan(nclimdiv_sample_text: Path) -> None:
    frame = parse_nclimdiv(nclimdiv_sample_text, element="27")
    row_1996 = frame[(frame["fips"] == "04027") & (frame["year"] == 1996)].iloc[0]
    assert pd.isna(row_1996["m07"])
    assert row_1996["m06"] == 100.0


def test_parse_maps_nclimdiv_state_code_to_fips(
    nclimdiv_sample_text: Path,
) -> None:
    """nClimDiv state 02 is Arizona (FIPS 04), not FIPS 02 (Alaska)."""
    frame = parse_nclimdiv(nclimdiv_sample_text, element="27")
    assert "02027" not in set(frame["fips"])
    assert "04027" in set(frame["fips"])


def test_build_exposure_summer_means(tmax_frame: pd.DataFrame) -> None:
    exposure, _ = build_exposure(tmax_frame)
    by_fips = exposure.set_index("fips")
    assert by_fips.loc["01001", "summer_mean_tmax"] == pytest.approx(80.0)
    assert by_fips.loc["04027", "summer_mean_tmax"] == pytest.approx(92.0)
    assert by_fips.loc["48001", "summer_mean_tmax"] == pytest.approx(60.0)


def test_build_exposure_anomaly_and_baseline(tmax_frame: pd.DataFrame) -> None:
    exposure, _ = build_exposure(tmax_frame)
    by_fips = exposure.set_index("fips")
    assert by_fips.loc["01001", "baseline_summer_mean_tmax"] == pytest.approx(80.0)
    assert by_fips.loc["01001", "anomaly"] == pytest.approx(0.0)
    assert by_fips.loc["04027", "baseline_summer_mean_tmax"] == pytest.approx(90.0)
    assert by_fips.loc["04027", "anomaly"] == pytest.approx(2.0)


def test_build_exposure_hot_months_proxy(tmax_frame: pd.DataFrame) -> None:
    exposure, _ = build_exposure(tmax_frame)
    by_fips = exposure.set_index("fips")
    assert by_fips.loc["01001", "hot_months"] == 0
    assert by_fips.loc["04027", "hot_months"] == 9
    assert by_fips.loc["48001", "hot_months"] == 0


def test_build_exposure_trend_slope(tmax_frame: pd.DataFrame) -> None:
    exposure, _ = build_exposure(tmax_frame)
    by_fips = exposure.set_index("fips")
    assert by_fips.loc["01001", "trend_per_decade"] == pytest.approx(0.0)
    # Summers 90 (1995), 92 (2005), 94 (2015): exactly +0.2 degF/year.
    assert by_fips.loc["04027", "trend_per_decade"] == pytest.approx(2.0)
    assert by_fips.loc["48001", "trend_per_decade"] == pytest.approx(0.0)


def test_build_exposure_annual_mean_max(tmax_frame: pd.DataFrame) -> None:
    exposure, _ = build_exposure(tmax_frame)
    by_fips = exposure.set_index("fips")
    assert by_fips.loc["01001", "annual_mean_max"] == pytest.approx(80.0)
    assert by_fips.loc["04027", "annual_mean_max"] == pytest.approx(75.5)
    assert by_fips.loc["48001", "annual_mean_max"] == pytest.approx(60.0)


def test_build_exposure_excludes_missing_summer_month(
    tmax_frame: pd.DataFrame,
) -> None:
    _, excluded = build_exposure(tmax_frame)
    assert excluded == 1  # Albany County, WY, Jul 1995 missing
    annual = build_summer_annual(tmax_frame)
    assert not ((annual["fips"] == "48001") & (annual["year"] == 1995)).any()


def test_build_exposure_excludes_non_conus(tmax_frame: pd.DataFrame) -> None:
    exposure, _ = build_exposure(tmax_frame)
    assert "02001" not in set(exposure["fips"])  # Alaska
    assert len(exposure) == 3


def test_build_summer_annual_rows_and_values(tmax_frame: pd.DataFrame) -> None:
    annual = build_summer_annual(tmax_frame)
    assert len(annual) == 9
    assert set(annual["n_months"]) == {3}
    row = annual[(annual["fips"] == "04027") & (annual["year"] == 2005)].iloc[0]
    assert row["summer_mean_tmax"] == pytest.approx(92.0)


def test_compute_exposure_score_normalisation() -> None:
    frame = pd.DataFrame(
        {
            "fips": ["X", "Y", "Z"],
            "summer_mean_tmax": [80.0, 100.0, 90.0],
            "anomaly": [0.0, 2.0, 1.0],
            "hot_months": [0, 90, 45],
            "trend_per_decade": [0.0, 2.0, 1.0],
        }
    )
    scored, norm = compute_exposure_score(frame)
    by_fips = scored.set_index("fips")
    assert by_fips.loc["X", "exposure_score"] == pytest.approx(0.0)
    assert by_fips.loc["Y", "exposure_score"] == pytest.approx(1.0)
    assert by_fips.loc["Z", "exposure_score"] == pytest.approx(0.5)
    assert norm["summer_mean_tmax"] == {"min": 80.0, "max": 100.0}
    assert norm["hot_months"] == {"min": 0.0, "max": 90.0}


def test_compute_hri_weights_and_tiers(scored_frame: pd.DataFrame) -> None:
    risk, cuts = compute_hri(scored_frame)
    by_fips = risk.set_index("fips")
    # HRI = 0.5 * exposure + 0.5 * rpl_themes; here both are equal, so HRI
    # equals each component.
    assert by_fips.loc["01001", "hri"] == pytest.approx(0.0)
    assert by_fips.loc["48505", "hri"] == pytest.approx(1.0)
    assert cuts == {"p20": 0.2, "p40": 0.4, "p60": 0.6, "p80": 0.8}
    assert by_fips.loc["01001", "tier"] == "Very low"
    assert by_fips.loc["04027", "tier"] == "Low"
    assert by_fips.loc["48001", "tier"] == "Moderate"
    assert by_fips.loc["06025", "tier"] == "High"
    assert by_fips.loc["48505", "tier"] == "Very high"


def test_compute_hri_quintile_boundary() -> None:
    """A county whose HRI lands exactly on the p80 cut is Very high."""
    frame = pd.DataFrame(
        {
            "fips": ["A", "B", "C", "D", "E", "F"],
            "exposure_score": [0.0, 0.25, 0.5, 0.75, 1.0, 0.8],
            "rpl_themes": [0.0, 0.25, 0.5, 0.75, 1.0, 0.8],
        }
    )
    risk, cuts = compute_hri(frame)
    assert cuts["p80"] == pytest.approx(0.8)
    boundary = risk[risk["fips"] == "F"].iloc[0]
    assert boundary["hri"] == pytest.approx(0.8)
    assert boundary["tier"] == "Very high"


def test_build_top20_ordering_and_cap(scored_frame: pd.DataFrame) -> None:
    risk, _ = compute_hri(scored_frame)
    top = build_top20(risk)
    assert len(top) == 5  # only 5 counties in the fixture; cap is 20
    assert list(top["fips"]) == ["48505", "06025", "48001", "04027", "01001"]
    assert top["hri"].is_monotonic_decreasing


def test_build_top20_caps_at_20() -> None:
    frame = pd.DataFrame(
        {
            "fips": [f"{i:05d}" for i in range(30)],
            "county": [f"C{i}" for i in range(30)],
            "state": ["XX"] * 30,
            "hri": [float(i) / 30 for i in range(30)],
            "exposure_score": [0.5] * 30,
            "rpl_themes": [0.5] * 30,
            "summer_mean_tmax": [85.0] * 30,
            "tier": ["Moderate"] * 30,
        }
    )
    assert len(build_top20(frame)) == 20


def test_join_drops_non_conus_and_counts(
    tmax_frame: pd.DataFrame, svi_frame: pd.DataFrame
) -> None:
    exposure, _ = build_exposure(tmax_frame)
    vulnerability, _ = build_vulnerability(svi_frame)
    risk, stats = join_and_index(exposure, vulnerability)
    assert stats["counties_joined"] == 3
    assert stats["dropped_non_conus"]["count"] == 2
    assert stats["dropped_non_conus"]["states"] == ["AK", "HI"]
    assert stats["unmatched_heat"] == []
    assert stats["unmatched_svi"] == []
    assert "hri" in risk.columns and "tier" in risk.columns


def test_join_reports_unmatched_both_ways(
    tmax_frame: pd.DataFrame, svi_frame: pd.DataFrame
) -> None:
    exposure, _ = build_exposure(tmax_frame)
    vulnerability, _ = build_vulnerability(svi_frame)
    # Drop the Wyoming SVI row: Albany County becomes unmatched heat.
    vulnerability = vulnerability[vulnerability["fips"] != "48001"]
    _, stats = join_and_index(exposure, vulnerability)
    assert stats["unmatched_heat"] == ["48001"]
    assert stats["counties_joined"] == 2


def test_build_vulnerability_drops_null_rpl(
    svi_frame: pd.DataFrame,
) -> None:
    frame = svi_frame.copy()
    frame.loc[frame["FIPS"] == "01001", "RPL_THEMES"] = None
    vulnerability, dropped = build_vulnerability(frame)
    assert dropped == 1
    assert "01001" not in set(vulnerability["fips"])


def test_build_state_summary() -> None:
    risk = pd.DataFrame(
        {
            "state": ["TX", "TX", "AZ"],
            "county": ["A", "B", "C"],
            "fips": ["48001", "48003", "04027"],
            "hri": [0.9, 0.5, 0.8],
            "exposure_score": [0.8, 0.5, 0.7],
            "rpl_themes": [1.0, 0.5, 0.9],
            "tier": ["Very high", "Moderate", "Very high"],
        }
    )
    summary = build_state_summary(risk)
    assert len(summary) == 2
    tx = summary[summary["state"] == "TX"].iloc[0]
    assert tx["n_counties"] == 2
    assert tx["mean_hri"] == pytest.approx(0.7)
    assert tx["max_hri_county"] == "A"
    assert tx["pct_very_high"] == pytest.approx(50.0)


def test_synthetic_determinism() -> None:
    first = generate_synthetic(42)
    second = generate_synthetic(42)
    pd.testing.assert_frame_equal(first, second)


def test_synthetic_ranges() -> None:
    frame = generate_synthetic(42)
    assert len(frame) == 100
    assert frame["summer_mean_tmax"].between(75.0, 105.0).all()
    assert frame["anomaly"].between(-1.0, 4.0).all()
    assert frame["hot_months"].between(0, 30).all()
    assert frame["rpl_themes"].between(0.0, 1.0).all()
    assert frame["trend_per_decade"].between(-0.5, 1.5).all()
    assert set(frame["state"]) == {"XX"}
    assert frame["fips"].min() == "99001" and frame["fips"].max() == "99100"
    assert frame["lon"].between(-125.0, -67.0).all()
    assert frame["lat"].between(25.0, 49.0).all()


def test_synthetic_annual_shape() -> None:
    frame = generate_synthetic(42)
    annual = generate_synthetic_annual(frame, 42)
    assert len(annual) == 100 * 30
    assert set(annual["year"]) == set(range(1995, 2025))
    assert set(annual["n_months"]) == {3}
