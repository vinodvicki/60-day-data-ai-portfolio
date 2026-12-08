"""Tests for the Day 31 pipeline: AQI, aggregations, site resolution,
synthetic fallback (plan.md §5.7)."""

from __future__ import annotations

import zipfile
from pathlib import Path

import pandas as pd
import pytest

from src.data_pipeline import (
    SITES,
    aqi_category,
    aqi_cross_check,
    build_aqi_category_summary,
    build_monthly_summary,
    build_naive_baseline,
    build_site_scorecard,
    compute_aqi,
    download_year,
    filter_to_sites,
    generate_synthetic,
    resolve_sites,
)

# AQI boundaries under the EPA 2024 revised breakpoints (see
# data_pipeline.py module docstring: the plan's §2.2 table is the pre-2024
# table; the downloaded files match the 2024 revision at 100.00% / 99.99%).
AQI_BOUNDARIES: list[tuple[float, int]] = [
    (0.0, 0),
    (9.0, 50),
    (9.1, 51),
    (35.4, 100),
    (35.5, 101),
    (55.4, 150),
    (55.5, 151),
    (125.4, 200),
    (125.5, 201),
    (225.4, 300),
    (225.5, 301),
    (325.4, 500),
]


@pytest.mark.parametrize("pm25,expected", AQI_BOUNDARIES)
def test_compute_aqi_boundaries(pm25: float, expected: int) -> None:
    """compute_aqi hits every 2024-revised breakpoint boundary exactly."""
    assert compute_aqi(pm25) == expected


def test_compute_aqi_truncates_to_band_precision() -> None:
    """A 2-decimal mean inside a 0.1-wide band gap is truncated to 1 dp
    first (EPA practice): 9.02 → 50, not a fall-through extrapolation.
    Regression: an untruncated 9.02 once produced AQI −130."""
    assert compute_aqi(9.02) == 50
    assert compute_aqi(9.09) == 50
    assert compute_aqi(35.45) == 100
    assert compute_aqi(55.49) == 150


def test_compute_aqi_extrapolates_above_top_band() -> None:
    """Above 325.4 µg/m³ the EPA extrapolates linearly (Big Bear file row:
    372.1 µg/m³ carries file AQI 593)."""
    assert compute_aqi(372.1) == 593


def test_compute_aqi_mid_band_values() -> None:
    """Spot values inside bands: 6.0 → 33, 20.0 → 71, 12.0 → 56."""
    assert compute_aqi(6.0) == 33
    assert compute_aqi(20.0) == 71
    assert compute_aqi(12.0) == 56


@pytest.mark.parametrize(
    "aqi,expected",
    [
        (0, "Good"),
        (50, "Good"),
        (51, "Moderate"),
        (100, "Moderate"),
        (101, "USG"),
        (150, "USG"),
        (151, "Unhealthy"),
        (200, "Unhealthy"),
        (201, "Very Unhealthy"),
        (300, "Very Unhealthy"),
        (301, "Hazardous"),
        (500, "Hazardous"),
        (593, "Hazardous"),
    ],
)
def test_aqi_category_boundaries(aqi: int, expected: str) -> None:
    """AQI category names follow the plan's §2.2 bands (AQI-value based)."""
    assert aqi_category(aqi) == expected


def test_add_aqi_prefers_file_value(daily_frame: pd.DataFrame) -> None:
    """add_aqi keeps the file AQI where present (never overwritten)."""
    fresno = daily_frame[daily_frame["city"] == "Fresno"]
    assert (fresno["aqi"] == fresno["aqi_file"]).all()


def test_add_aqi_computes_where_missing(daily_frame: pd.DataFrame) -> None:
    """add_aqi computes AQI from the mean where the file value is missing."""
    oakland = daily_frame[daily_frame["city"] == "Oakland"]
    missing = oakland[oakland["aqi_file"].isna()]
    assert len(missing) == 10  # days 11–20
    assert missing["aqi"].tolist() == [compute_aqi(v) for v in missing["pm25_mean"]]


def test_aqi_cross_check_exact_match(daily_frame: pd.DataFrame) -> None:
    """Cross-check is 100% on the fixture (file AQI built from the same
    breakpoints)."""
    assert aqi_cross_check(daily_frame) == pytest.approx(100.0)


def test_aqi_cross_check_detects_mismatch(daily_frame: pd.DataFrame) -> None:
    """A deliberately wrong file AQI lowers the cross-check rate."""
    frame = daily_frame.copy()
    frame.loc[frame["city"] == "Fresno", "aqi_file"] = 999.0
    assert aqi_cross_check(frame) < 100.0


def test_scorecard_hand_computed_values(
    daily_frame: pd.DataFrame, sites_frame: pd.DataFrame
) -> None:
    """Scorecard annual means / counts / coverage against hand-computed
    values on the fixture frame."""
    card = build_site_scorecard(daily_frame, sites_frame)
    by_city = card.set_index("city")
    # San Francisco: 19 days × 6.0 → mean 6.0, AQI 33, all Good.
    sf = by_city.loc["San Francisco"]
    assert sf["observed_days"] == 19
    assert sf["coverage_pct"] == pytest.approx(100.0 * 19 / 731, abs=0.01)
    assert sf["mean_pm25"] == pytest.approx(6.0)
    assert sf["mean_aqi"] == pytest.approx(33.0)
    assert sf["days_good"] == 19
    assert sf["usg_or_worse_days"] == 0
    assert sf["exceed_gt12_days"] == 0
    assert sf["exceed_gt35_days"] == 0
    # Oakland: (10×9 + 9×12 + 40)/20 = 11.9; AQI (10×50 + 9×56 + 112)/20 = 55.8.
    oak = by_city.loc["Oakland"]
    assert oak["observed_days"] == 20
    assert oak["mean_pm25"] == pytest.approx(11.9)
    assert oak["mean_aqi"] == pytest.approx(55.8)
    assert oak["days_good"] == 10
    assert oak["days_moderate"] == 9
    assert oak["days_usg"] == 1
    assert oak["usg_or_worse_days"] == 1
    assert oak["exceed_gt12_days"] == 1
    assert oak["exceed_gt35_days"] == 1
    # Fresno: (9.1 + 19×20)/20 = 19.455; AQI (51 + 19×71)/20 = 70.0.
    fre = by_city.loc["Fresno"]
    assert fre["mean_pm25"] == pytest.approx(19.455, abs=0.01)
    assert fre["mean_aqi"] == pytest.approx(70.0)
    assert fre["days_moderate"] == 20
    assert fre["exceed_gt12_days"] == 19
    assert fre["exceed_gt35_days"] == 0
    # Ranked dirtiest → cleanest.
    assert list(card["city"]) == ["Fresno", "Oakland", "San Francisco"]


def test_scorecard_missing_vs_partial_separate(
    daily_frame: pd.DataFrame, sites_frame: pd.DataFrame
) -> None:
    """Missing days (no row) and partial days (Observation Percent < 100)
    are reported separately, never conflated."""
    card = build_site_scorecard(daily_frame, sites_frame)
    by_city = card.set_index("city")
    sf = by_city.loc["San Francisco"]
    assert sf["observed_days"] == 19  # 1 missing day of 20
    assert sf["coverage_pct"] == pytest.approx(100.0 * 19 / 731, abs=0.01)
    # 18 of 19 observed days are full (day 5 is partial at 50%).
    assert sf["full_days_pct"] == pytest.approx(100.0 * 18 / 19, abs=0.01)
    assert sf["mean_observation_percent"] == pytest.approx(
        (18 * 100.0 + 50.0) / 19, abs=0.01
    )
    oak = by_city.loc["Oakland"]
    assert oak["full_days_pct"] == pytest.approx(100.0)


def test_monthly_summary_year_split(
    daily_frame: pd.DataFrame, sites_frame: pd.DataFrame
) -> None:
    """Monthly summary keeps the year split and flags pooled rows."""
    monthly = build_monthly_summary(daily_frame, sites_frame)
    jan2023 = monthly[(monthly["year"] == 2023) & (monthly["month"] == 1)]
    assert len(jan2023) == 3
    assert jan2023.set_index("city").loc["San Francisco", "mean_pm25"] == pytest.approx(
        6.0
    )
    assert jan2023.set_index("city").loc["Oakland", "n"] == 20
    pooled = monthly[monthly["year"] == "pooled"]
    assert len(pooled) == 3
    assert pooled.set_index("city").loc["Fresno", "mean_pm25"] == pytest.approx(
        19.455, abs=0.01
    )


def test_yoy_change(two_year_frame: pd.DataFrame, sites_frame: pd.DataFrame) -> None:
    """YoY change is the 2024 minus 2023 annual mean (two-point comparison)."""
    card = build_site_scorecard(two_year_frame, sites_frame)
    row = card[card["city"] == "San Francisco"].iloc[0]
    assert row["yoy_mean_pm25_change"] == pytest.approx(7.6)
    assert row["yoy_usg_or_worse_change"] == 1


def test_naive_baseline_low_n_flag(
    daily_frame: pd.DataFrame, sites_frame: pd.DataFrame
) -> None:
    """Baseline cells with n < 10 are flagged low-n; others are not."""
    baseline = build_naive_baseline(daily_frame, sites_frame)
    sf_jan = baseline[
        (baseline["city"] == "San Francisco") & (baseline["month"] == 1)
    ].iloc[0]
    assert sf_jan["n"] == 19
    assert sf_jan["mean_pm25"] == pytest.approx(6.0)
    assert not bool(sf_jan["low_n"])
    # A 3-day cell is low-n.
    small = daily_frame[daily_frame["city"] == "Fresno"].head(3)
    small_base = build_naive_baseline(small, sites_frame)
    assert small_base.iloc[0]["n"] == 3
    assert bool(small_base.iloc[0]["low_n"])


def test_aqi_category_summary_shares(
    daily_frame: pd.DataFrame, sites_frame: pd.DataFrame
) -> None:
    """Category summary carries all six categories per site with shares."""
    summary = build_aqi_category_summary(daily_frame, sites_frame)
    assert len(summary) == 18  # 3 sites × 6 categories
    oak_good = summary[
        (summary["city"] == "Oakland") & (summary["aqi_category"] == "Good")
    ].iloc[0]
    assert oak_good["days"] == 10
    assert oak_good["share_pct"] == pytest.approx(50.0)
    assert summary.groupby("city")["share_pct"].sum().sub(100.0).abs().max() < 0.02


def _raw_row(
    state: int,
    county: int,
    site: int,
    poc: int,
    city: str,
    county_name: str,
    name: str,
    date: str,
) -> dict[str, object]:
    return {
        "State Code": state,
        "County Code": county,
        "Site Num": site,
        "POC": poc,
        "Latitude": 37.0,
        "Longitude": -122.0,
        "Date Local": date,
        "Local Site Name": name,
        "State Name": "California",
        "County Name": county_name,
        "City Name": city,
    }


def test_resolve_sites_most_observed_and_tiebreak(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """resolve_sites picks the most-observed site per city; ties break by
    lowest Site Num, then lowest POC."""
    import src.data_pipeline as dp

    monkeypatch.setattr(
        dp,
        "SITES",
        [
            {"city": "Alpha", "county": "Alpha County", "setting": "Test"},
            {"city": "Beta", "county": "Beta County", "setting": "Test"},
        ],
    )
    rows: list[dict[str, object]] = []
    # Alpha: site 100 (5 days) vs site 99 (5 days, tie) vs site 101 (3 days).
    for day in range(1, 6):
        rows.append(
            _raw_row(
                6, 1, 100, 3, "Alpha", "Alpha County", "Alpha A", f"2023-01-{day:02d}"
            )
        )
        rows.append(
            _raw_row(
                6, 1, 99, 3, "Alpha", "Alpha County", "Alpha B", f"2023-01-{day:02d}"
            )
        )
    for day in range(1, 4):
        rows.append(
            _raw_row(
                6, 1, 101, 1, "Alpha", "Alpha County", "Alpha C", f"2023-01-{day:02d}"
            )
        )
    # Beta has no city rows; Beta County has Gamma-city site 200 (4 days).
    for day in range(1, 5):
        rows.append(
            _raw_row(
                6, 2, 200, 3, "Gamma", "Beta County", "Gamma Site", f"2023-01-{day:02d}"
            )
        )
    sites = resolve_sites([pd.DataFrame(rows)])
    alpha = sites[sites["city"] == "Alpha"].iloc[0]
    assert int(alpha["site_num"]) == 99  # tie-break: lowest Site Num
    assert int(alpha["observed_days"]) == 5
    beta = sites[sites["city"] == "Beta"].iloc[0]
    assert bool(beta["substituted"])
    assert int(beta["site_num"]) == 200
    assert beta["site_name"] == "Gamma Site"


def test_resolve_sites_los_angeles_downtown_preference(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Los Angeles prefers a site whose name contains Downtown / Central
    Los Angeles over the most-observed site."""
    import src.data_pipeline as dp

    monkeypatch.setattr(
        dp,
        "SITES",
        [{"city": "Los Angeles", "county": "Los Angeles", "setting": "LA Basin"}],
    )
    rows: list[dict[str, object]] = []
    for day in range(1, 8):
        rows.append(
            _raw_row(
                6,
                37,
                1103,
                3,
                "Los Angeles",
                "Los Angeles",
                "Los Angeles-North Main Street",
                f"2023-01-{day:02d}",
            )
        )
    for day in range(1, 4):
        rows.append(
            _raw_row(
                6,
                37,
                1104,
                3,
                "Los Angeles",
                "Los Angeles",
                "Downtown LA Monitor",
                f"2023-01-{day:02d}",
            )
        )
    sites = resolve_sites([pd.DataFrame(rows)])
    row = sites.iloc[0]
    assert int(row["site_num"]) == 1104
    assert row["site_name"] == "Downtown LA Monitor"


def test_filter_to_sites_merges_row_types() -> None:
    """One row per site-day: mean + file AQI from the 24-HR BLK AVG row,
    max + completeness from the 1 HOUR row."""
    sites = pd.DataFrame(
        [
            {
                "city": "San Francisco",
                "epa_city": "San Francisco",
                "county": "San Francisco",
                "setting": "Coastal",
                "state_code": 6,
                "county_code": 75,
                "site_num": 5,
                "poc": 3,
                "site_name": "San Francisco",
                "latitude": 37.76,
                "longitude": -122.39,
                "observed_days": 1,
                "substituted": False,
                "substitution_note": "",
            }
        ]
    )
    raw = pd.DataFrame(
        [
            {
                "State Code": 6,
                "County Code": 75,
                "Site Num": 5,
                "POC": 3,
                "Latitude": 37.76,
                "Longitude": -122.39,
                "Datum": "NAD83",
                "Sample Duration": "1 HOUR",
                "Date Local": "2023-01-01",
                "Observation Count": 23,
                "Observation Percent": 96.0,
                "Arithmetic Mean": 6.04,
                "1st Max Value": 15.0,
                "AQI": None,
                "Local Site Name": "San Francisco",
                "State Name": "California",
                "County Name": "San Francisco",
                "City Name": "San Francisco",
            },
            {
                "State Code": 6,
                "County Code": 75,
                "Site Num": 5,
                "POC": 3,
                "Latitude": 37.76,
                "Longitude": -122.39,
                "Datum": "NAD83",
                "Sample Duration": "24-HR BLK AVG",
                "Date Local": "2023-01-01",
                "Observation Count": 1,
                "Observation Percent": 100.0,
                "Arithmetic Mean": 6.0,
                "1st Max Value": 6.0,
                "AQI": 33.0,
                "Local Site Name": "San Francisco",
                "State Name": "California",
                "County Name": "San Francisco",
                "City Name": "San Francisco",
            },
        ]
    )
    out = filter_to_sites(raw, sites)
    assert len(out) == 1
    row = out.iloc[0]
    assert row["pm25_mean"] == pytest.approx(6.0)  # BLK AVG mean
    assert row["pm25_max"] == pytest.approx(15.0)  # 1 HOUR max
    assert row["observation_count"] == 23  # 1 HOUR completeness
    assert row["observation_percent"] == pytest.approx(96.0)
    assert row["aqi_file"] == pytest.approx(33.0)  # BLK AVG file AQI


def test_synthetic_determinism() -> None:
    """Synthetic generator (seed 42) produces an identical frame twice."""
    first = generate_synthetic()
    second = generate_synthetic()
    pd.testing.assert_frame_equal(first, second)


def test_synthetic_ranges_and_missingness() -> None:
    """Synthetic sites sit in the brief's base-level ranges and carry
    ~4% missing days plus ~4% partial days."""
    frame = generate_synthetic()
    assert 7000 < len(frame) < 7600  # 10 × 731 minus ~4% missing
    assert frame["city"].nunique() == 10
    assert frame["site_name"].str.contains("Synthetic Site").all()
    means = frame.groupby("city")["pm25_mean"].mean()
    coastal = ["San Francisco", "Oakland", "San Jose", "Long Beach"]
    valley = [
        "Sacramento",
        "Stockton",
        "Fresno",
        "Bakersfield",
        "Los Angeles",
        "Riverside",
    ]
    for city in coastal:
        assert 5.0 < means[city] < 12.0, city
    for city in valley:
        assert 9.0 < means[city] < 17.0, city
    partial = (frame["observation_percent"] < 100.0).mean()
    assert 0.02 < partial < 0.06
    assert frame["aqi"].between(0, 500).all()


def test_download_year_uses_cache(tmp_path: Path) -> None:
    """A cached non-empty ZIP is reused without any network request."""
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    zipped = raw_dir / "daily_88101_2023.zip"
    with zipfile.ZipFile(zipped, "w") as zf:
        zf.writestr("daily_88101_2023.csv", "State Code,Date Local\n6,2023-01-01\n")
    assert download_year(2023, raw_dir) == zipped


def test_site_list_is_the_plan_twelve() -> None:
    """The fixed site list is exactly the 12 plan cities in listed order."""
    assert len(SITES) == 12
    assert SITES[0]["city"] == "San Francisco"
    assert SITES[-1]["city"] == "San Diego"
    assert SITES[8]["city"] == "Long Beach"
    assert SITES[9]["city"] == "Riverside"
