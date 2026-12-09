"""Day 32 tests — sys.path bootstrap + small seeded synthetic fixtures.

All fixtures are test-only, clearly labelled synthetic, and never written
to data/. The county frames use hand-computed values so the pipeline
tests assert exact numbers, not re-derived ones.
"""

from __future__ import annotations

import sys
from collections.abc import Sequence
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _fw_row(
    state: str, county: str, element: str, year: int, months: list[float]
) -> str:
    """One fixed-width nClimDiv row: 11-char key + 12 x 7-char values."""
    key = f"{state}{county}{element}{year}"
    values = "".join(f"{value:7.2f}" for value in months)
    return key + values


@pytest.fixture
def nclimdiv_sample_text(tmp_path: Path) -> Path:
    """Hand-built fixed-width sample: element 27 kept, 02 dropped,
    -99.90 -> NaN, FIPS zero-padded, nClimDiv state code mapped to FIPS
    (02 Arizona -> 04)."""
    lines = [
        # Autauga-like AL county, element 27, all months 80.0, year 1995
        _fw_row("01", "001", "27", 1995, [80.0] * 12),
        # Same county, element 02 (mean temp) — must be dropped by parse
        _fw_row("01", "001", "02", 1995, [70.0] * 12),
        # Yuma-like AZ county (nClimDiv state 02 -> FIPS 04), Jun-Aug 100
        _fw_row(
            "02",
            "027",
            "27",
            1995,
            [70.0, 70.0, 70.0, 70.0, 70.0, 100.0, 100.0, 100.0, 70.0, 70.0, 70.0, 70.0],
        ),
        # Same AZ county, Jul missing (-99.90) in 1996
        _fw_row(
            "02",
            "027",
            "27",
            1996,
            [
                70.0,
                70.0,
                70.0,
                70.0,
                70.0,
                100.0,
                -99.90,
                100.0,
                70.0,
                70.0,
                70.0,
                70.0,
            ],
        ),
    ]
    path = tmp_path / "climdiv-sample"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def _tmax_row(
    fips: str, year: int, months: Sequence[float | None]
) -> dict[str, object]:
    row: dict[str, object] = {"fips": fips, "year": year}
    for i, value in enumerate(months, start=1):
        row[f"m{i:02d}"] = value
    return row


@pytest.fixture
def tmax_frame() -> pd.DataFrame:
    """Small tmax frame with hand-computed expectations.

    - 01001: every month 80.0 in every year -> summer 80, anomaly 0,
      hot months 0, trend 0, annual mean 80.
    - 02027 (nClimDiv state 02 -> FIPS 04027): baseline summers 90;
      recent summers 90 (1995), 92 (2005), 94 (2015) -> recent mean 92,
      anomaly +2, hot months 9 (Jun-Aug >= 90, 3 years), trend +2.0/ decade,
      annual mean 75.5.
    - 48001: Jul 1995 missing -> that county-year excluded from the summer
      mean; otherwise 60.0 everywhere.
    - 50001 (Alaska, nClimDiv state 50 -> FIPS 02001): must be excluded
      from build_exposure (CONUS scope).
    """
    rows: list[dict[str, object]] = []
    for year in (1961, 1990, 1995, 2005, 2015, 2024):
        rows.append(_tmax_row("01001", year, [80.0] * 12))
    for year, summer in (
        (1961, 90.0),
        (1990, 90.0),
        (1995, 90.0),
        (2005, 92.0),
        (2015, 94.0),
    ):
        months = [70.0] * 12
        months[5] = months[6] = months[7] = summer
        rows.append(_tmax_row("04027", year, months))
    for year in (1961, 1990, 2005, 2015):
        rows.append(_tmax_row("48001", year, [60.0] * 12))
    months_1995: list[float | None] = [60.0] * 12
    months_1995[6] = None  # Jul missing -> 1995 excluded from summer mean
    rows.append(_tmax_row("48001", 1995, months_1995))
    for year in (1961, 1990, 1995, 2005, 2015, 2024):
        rows.append(_tmax_row("02001", year, [50.0] * 12))
    return pd.DataFrame(rows)


@pytest.fixture
def svi_frame() -> pd.DataFrame:
    """Small SVI frame: 3 CONUS counties + AK + HI (dropped at the join)."""
    return pd.DataFrame(
        [
            {
                "FIPS": "01001",
                "COUNTY": "Autauga County",
                "ST_ABBR": "AL",
                "RPL_THEMES": 0.5,
                "RPL_THEME1": 0.5,
                "RPL_THEME2": 0.5,
                "RPL_THEME3": 0.5,
                "RPL_THEME4": 0.5,
                "EP_AGE65": 15.0,
                "EP_POV150": 20.0,
                "EP_DISABL": 12.0,
                "EP_NOVEH": 5.0,
                "EP_MOBILE": 10.0,
                "EP_CROWD": 2.0,
                "EP_MINRTY": 30.0,
                "EP_AGE17": 22.0,
            },
            {
                "FIPS": "04027",
                "COUNTY": "Yuma County",
                "ST_ABBR": "AZ",
                "RPL_THEMES": 0.9,
                "RPL_THEME1": 0.9,
                "RPL_THEME2": 0.8,
                "RPL_THEME3": 0.95,
                "RPL_THEME4": 0.85,
                "EP_AGE65": 16.0,
                "EP_POV150": 35.0,
                "EP_DISABL": 14.0,
                "EP_NOVEH": 7.0,
                "EP_MOBILE": 25.0,
                "EP_CROWD": 8.0,
                "EP_MINRTY": 80.0,
                "EP_AGE17": 27.0,
            },
            {
                "FIPS": "48001",
                "COUNTY": "Albany County",
                "ST_ABBR": "WY",
                "RPL_THEMES": 0.2,
                "RPL_THEME1": 0.2,
                "RPL_THEME2": 0.2,
                "RPL_THEME3": 0.2,
                "RPL_THEME4": 0.2,
                "EP_AGE65": 12.0,
                "EP_POV150": 15.0,
                "EP_DISABL": 10.0,
                "EP_NOVEH": 3.0,
                "EP_MOBILE": 5.0,
                "EP_CROWD": 1.0,
                "EP_MINRTY": 10.0,
                "EP_AGE17": 20.0,
            },
            {
                "FIPS": "02001",
                "COUNTY": "Aleutians East Borough",
                "ST_ABBR": "AK",
                "RPL_THEMES": 0.7,
                "RPL_THEME1": 0.7,
                "RPL_THEME2": 0.7,
                "RPL_THEME3": 0.7,
                "RPL_THEME4": 0.7,
                "EP_AGE65": 10.0,
                "EP_POV150": 10.0,
                "EP_DISABL": 10.0,
                "EP_NOVEH": 10.0,
                "EP_MOBILE": 10.0,
                "EP_CROWD": 10.0,
                "EP_MINRTY": 50.0,
                "EP_AGE17": 20.0,
            },
            {
                "FIPS": "15001",
                "COUNTY": "Hawaii County",
                "ST_ABBR": "HI",
                "RPL_THEMES": 0.6,
                "RPL_THEME1": 0.6,
                "RPL_THEME2": 0.6,
                "RPL_THEME3": 0.6,
                "RPL_THEME4": 0.6,
                "EP_AGE65": 18.0,
                "EP_POV150": 18.0,
                "EP_DISABL": 12.0,
                "EP_NOVEH": 4.0,
                "EP_MOBILE": 6.0,
                "EP_CROWD": 3.0,
                "EP_MINRTY": 60.0,
                "EP_AGE17": 21.0,
            },
        ]
    )


@pytest.fixture
def scored_frame() -> pd.DataFrame:
    """Five counties with known exposure scores and HRI values.

    exposure_score / rpl_themes pairs give HRI = 0.0, 0.25, 0.5, 0.75, 1.0;
    quintile cuts are p20 0.2, p40 0.4, p60 0.6, p80 0.8.
    """
    return pd.DataFrame(
        {
            "fips": ["01001", "04027", "48001", "06025", "48505"],
            "county": ["A", "B", "C", "D", "E"],
            "state": ["AL", "AZ", "WY", "CA", "TX"],
            "summer_mean_tmax": [80.0, 100.0, 90.0, 105.0, 95.0],
            "baseline_summer_mean_tmax": [80.0, 98.0, 89.0, 103.0, 94.0],
            "anomaly": [0.0, 2.0, 1.0, 2.0, 1.0],
            "hot_months": [0, 90, 45, 120, 60],
            "trend_per_decade": [0.0, 2.0, 1.0, 1.5, 0.5],
            "annual_mean_max": [80.0, 75.5, 70.0, 85.0, 78.0],
            "rpl_themes": [0.0, 0.25, 0.5, 0.75, 1.0],
            "rpl_theme1": [0.0, 0.25, 0.5, 0.75, 1.0],
            "rpl_theme2": [0.0, 0.25, 0.5, 0.75, 1.0],
            "rpl_theme3": [0.0, 0.25, 0.5, 0.75, 1.0],
            "rpl_theme4": [0.0, 0.25, 0.5, 0.75, 1.0],
            "ep_age65": [15.0] * 5,
            "ep_pov150": [20.0] * 5,
            "ep_disabl": [12.0] * 5,
            "ep_noveh": [5.0] * 5,
            "ep_mobile": [10.0] * 5,
            "ep_crowd": [2.0] * 5,
            "ep_minrty": [30.0] * 5,
            "ep_age17": [22.0] * 5,
            "exposure_score": [0.0, 0.25, 0.5, 0.75, 1.0],
        }
    )


@pytest.fixture
def tmp_data_source(tmp_path: Path) -> Path:
    """A tmp data_source.json for the version-stamp test (never the real one)."""
    path = tmp_path / "data_source.json"
    path.write_text('{"source": "test", "version": "1.0.0"}\n', encoding="utf-8")
    return path


@pytest.fixture
def tiny_geojson(tmp_path: Path) -> Path:
    """Two-county GeoJSON fixture: unit squares for FIPS 01001 and 04027."""
    import json

    geojson = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "id": "01001",
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [[[0, 0], [1, 0], [1, 1], [0, 1], [0, 0]]],
                },
            },
            {
                "type": "Feature",
                "id": "04027",
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [[[2, 0], [3, 0], [3, 1], [2, 1], [2, 0]]],
                },
            },
        ],
    }
    path = tmp_path / "geojson-counties-fips.json"
    path.write_text(json.dumps(geojson), encoding="utf-8")
    return path
