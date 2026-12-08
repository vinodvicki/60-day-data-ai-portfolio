"""Test fixtures for Day 31 — sys.path bootstrap + seeded synthetic frames.

The fixtures are small, test-only synthetic frames (clearly labelled
synthetic) and are never written to ``data/``.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.data_pipeline import DAILY_COLUMNS, compute_aqi

# Three resolved test sites (fake EPA keys, plan-city labels).
TEST_SITES: list[dict[str, object]] = [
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
        "latitude": 37.76595,
        "longitude": -122.39904,
        "observed_days": 19,
        "substituted": False,
        "substitution_note": "",
    },
    {
        "city": "Oakland",
        "epa_city": "Oakland",
        "county": "Alameda",
        "setting": "Bay Area",
        "state_code": 6,
        "county_code": 1,
        "site_num": 9,
        "poc": 3,
        "site_name": "Oakland",
        "latitude": 37.765,
        "longitude": -122.27,
        "observed_days": 20,
        "substituted": False,
        "substitution_note": "",
    },
    {
        "city": "Fresno",
        "epa_city": "Fresno",
        "county": "Fresno",
        "setting": "Central Valley",
        "state_code": 6,
        "county_code": 19,
        "site_num": 11,
        "poc": 3,
        "site_name": "Fresno - Garland",
        "latitude": 36.78,
        "longitude": -119.77,
        "observed_days": 20,
        "substituted": False,
        "substitution_note": "",
    },
]


@pytest.fixture()
def sites_frame() -> pd.DataFrame:
    """The 3 test sites as a resolved-sites frame."""
    return pd.DataFrame(TEST_SITES)


@pytest.fixture()
def daily_frame() -> pd.DataFrame:
    """~59-row synthetic frame: 3 sites × 20 days (2023-01-01..20).

    San Francisco: 19 observed days (day 20 missing), pm25 6.0 throughout,
    day 5 partial (Observation Percent 50.0). Oakland: 20 days, 9.0 for
    days 1–10, 12.0 for days 11–19, 40.0 (USG) on day 20; file AQI present
    only on days 1–10 (computed path for the rest). Fresno: 20 days,
    20.0 throughout except 9.1 (Moderate boundary) on day 1; file AQI
    present everywhere. Hand-computed expectations live in test_pipeline.
    """
    rows: list[dict[str, object]] = []
    dates = pd.date_range("2023-01-01", periods=20, freq="D")
    specs = [
        # (city, site_name, key, pm25 per day, obs_pct per day, aqi_file?)
        (
            "San Francisco",
            "San Francisco",
            (6, 75, 5, 3),
            [6.0] * 19,
            [100.0] * 4 + [50.0] + [100.0] * 14,
            True,
        ),
        (
            "Oakland",
            "Oakland",
            (6, 1, 9, 3),
            [9.0] * 10 + [12.0] * 9 + [40.0],
            [100.0] * 20,
            "first10",
        ),
        (
            "Fresno",
            "Fresno - Garland",
            (6, 19, 11, 3),
            [9.1] + [20.0] * 19,
            [100.0] * 20,
            True,
        ),
    ]
    for city, site_name, key, pm25s, obs_pcts, aqi_mode in specs:
        state_code, county_code, site_num, poc = key
        for idx, (date, pm25, obs_pct) in enumerate(zip(dates, pm25s, obs_pcts)):
            if city == "San Francisco" and idx == 19:
                continue  # missing day
            if aqi_mode is True:
                aqi_file: float | None = float(compute_aqi(float(pm25)))
            elif aqi_mode == "first10" and idx < 10:
                aqi_file = float(compute_aqi(float(pm25)))
            else:
                aqi_file = None
            rows.append(
                {
                    "state_code": state_code,
                    "county_code": county_code,
                    "site_num": site_num,
                    "poc": poc,
                    "site_name": site_name,
                    "city": city,
                    "state": "California",
                    "latitude": 37.0,
                    "longitude": -122.0,
                    "date_local": date.strftime("%Y-%m-%d"),
                    "pm25_mean": float(pm25),
                    "pm25_max": float(pm25) * 1.5,
                    "aqi_file": aqi_file,
                    "observation_count": int(obs_pct / 100.0 * 24),
                    "observation_percent": float(obs_pct),
                }
            )
    frame = pd.DataFrame(rows, columns=[c for c in DAILY_COLUMNS if c != "aqi"])
    from src.data_pipeline import add_aqi

    return add_aqi(frame)[DAILY_COLUMNS]


@pytest.fixture()
def two_year_frame(sites_frame: pd.DataFrame) -> pd.DataFrame:
    """One site, 5 days in Jan 2023 (mean 10.0) and 5 days in Jan 2024
    (4 × 12.0 + 1 × 40.0 = mean 17.6): YoY change +7.6 µg/m³,
    USG-or-worse 0 → 1."""
    rows: list[dict[str, object]] = []
    for year, pm25 in ((2023, 10.0), (2024, 12.0)):
        for day in range(1, 6):
            rows.append(
                {
                    "state_code": 6,
                    "county_code": 75,
                    "site_num": 5,
                    "poc": 3,
                    "site_name": "San Francisco",
                    "city": "San Francisco",
                    "state": "California",
                    "latitude": 37.76595,
                    "longitude": -122.39904,
                    "date_local": f"{year}-01-{day:02d}",
                    "pm25_mean": pm25,
                    "pm25_max": pm25 * 1.5,
                    "aqi_file": float(compute_aqi(pm25)),
                    "observation_count": 24,
                    "observation_percent": 100.0,
                }
            )
    # One USG-or-worse day in 2024 (40.0 µg/m³ replaces a 12.0 day).
    rows[-1]["pm25_mean"] = 40.0
    rows[-1]["pm25_max"] = 60.0
    rows[-1]["aqi_file"] = float(compute_aqi(40.0))
    frame = pd.DataFrame(rows, columns=[c for c in DAILY_COLUMNS if c != "aqi"])
    from src.data_pipeline import add_aqi

    return add_aqi(frame)[DAILY_COLUMNS]


@pytest.fixture()
def tmp_data_source(tmp_path: Path) -> Path:
    """A tmp copy of a data_source.json record (never the real file)."""
    record = {
        "source": "EPA AirData",
        "base_url": "https://aqs.epa.gov/aqsweb/airdata",
        "access_date": "2026-12-08",
        "synthetic": False,
        "seed": None,
        "version": "1.0.0",
    }
    path = tmp_path / "data_source.json"
    path.write_text(json.dumps(record, indent=2), encoding="utf-8")
    return path
