"""Day 33 tests — sys.path bootstrap + small seeded synthetic fixtures.

All fixtures are test-only, clearly labelled synthetic, and never written
to data/. The fixed-width sample and the monthly frames use
hand-computed values so the pipeline tests assert exact numbers, not
re-derived ones.
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _fw_row(area: str, element: str, year: int, months: list[float]) -> str:
    """One fixed-width nClimDiv STATE row.

    Layout: state code chars 1-3, division digit char 4 (= 0), element
    code chars 5-6, year chars 7-10, then 12 monthly values of 7 chars.
    """
    key = f"{area}0{element}{year}"
    values = "".join(f"{value:7.2f}" for value in months)
    return key + values


@pytest.fixture
def nclimdiv_state_sample(tmp_path: Path) -> dict[str, Path]:
    """Hand-built fixed-width state samples (tmax + pcpn).

    - Area 110, element 27, year 2020: tmax all months 60.0, Dec -99.90.
    - Area 004, element 27, year 2020: tmax Jan 50.0 … Dec 55.0.
    - Area 110, element 02 (mean temp) in the tmax file: must be dropped.
    - Area 110, element 01, year 2020: pcpn all months 2.00, Mar -9.99.
    - Area 004, element 01, year 2020: pcpn Jan 4.00 … Dec 3.00.
    """
    tmax_lines = [
        _fw_row(
            "110",
            "27",
            2020,
            [60.0] * 11 + [-99.90],
        ),
        _fw_row(
            "004",
            "27",
            2020,
            [50.0, 52.0, 58.0, 64.0, 70.0, 78.0, 84.0, 83.0, 76.0, 66.0, 56.0, 55.0],
        ),
        _fw_row("110", "02", 2020, [55.0] * 12),
    ]
    pcpn_lines = [
        _fw_row("110", "01", 2020, [2.00, 2.00, -9.99] + [2.00] * 9),
        _fw_row(
            "004",
            "01",
            2020,
            [4.00, 3.50, 3.00, 1.50, 0.80, 0.30, 0.10, 0.20, 0.50, 1.00, 2.00, 3.00],
        ),
    ]
    tmax_path = tmp_path / "climdiv-tmaxst-test"
    pcpn_path = tmp_path / "climdiv-pcpnst-test"
    tmax_path.write_text("\n".join(tmax_lines) + "\n", encoding="utf-8")
    pcpn_path.write_text("\n".join(pcpn_lines) + "\n", encoding="utf-8")
    return {"tmax": tmax_path, "pcpn": pcpn_path}


@pytest.fixture
def monthly_frame() -> pd.DataFrame:
    """~60-row monthly weather frame with known anomalies and sales.

    National (110): 2022-01 – 2024-12 (36 months), tmax anomaly cycles
    -2, 0, +2; pcpn anomaly 0. California (004): 2022-01 – 2023-12
    (24 months), same pattern. No pandemic months in this frame; the
    pandemic flag is covered by the pair fixture.
    """
    rows: list[dict[str, object]] = []
    for area, months in (("110", 36), ("004", 24)):
        for i in range(months):
            year = 2022 + i // 12
            month = i % 12 + 1
            cycle = [-2.0, 0.0, 2.0][i % 3]
            rows.append(
                {
                    "area": area,
                    "year_month": f"{year}-{month:02d}",
                    "tmax": 60.0 + cycle,
                    "pcpn": 2.0,
                    "tmax_anomaly": cycle,
                    "pcpn_anomaly": 0.0,
                    "tmax_yoy": cycle,
                    "pcpn_yoy": 0.0,
                }
            )
    return pd.DataFrame(rows)


@pytest.fixture
def normals_frame() -> pd.DataFrame:
    """Hand-computed 1991–2020 calendar-month normals for both areas."""
    rows: list[dict[str, object]] = []
    for area in ("110", "004"):
        for month in range(1, 13):
            rows.append(
                {
                    "area": area,
                    "month_num": month,
                    "tmax_normal": 60.0,
                    "pcpn_normal": 2.0,
                }
            )
    return pd.DataFrame(rows)


@pytest.fixture
def pair_frame() -> pd.DataFrame:
    """Joined-pair fixture with a known lag -1 signal and a pandemic month.

    12 months, 2020-01 – 2020-12. tmax anomaly w = [0, 5, 1, 4, 2, 3,
    0, 5, 1, 4, 2, 3]; sales[t] = w[t-1] (weather leads sales by one
    month), so lag -1 r = 1.0. 2020-01 is a pandemic month.
    """
    w = [0.0, 5.0, 1.0, 4.0, 2.0, 3.0, 0.0, 5.0, 1.0, 4.0, 2.0, 3.0]
    p = [0.0, 0.5, -0.5, 1.0, 0.0, 0.5, -0.5, 1.0, 0.0, 0.5, -0.5, 1.0]
    sales = [np.nan] + w[:-1]
    months = [f"2020-{m:02d}" for m in range(1, 13)]
    frame = pd.DataFrame(
        {
            "year_month": months,
            "tmax_anomaly": w,
            "pcpn_anomaly": p,
            "tmax_yoy": w,
            "pcpn_yoy": p,
            "sales": sales,
            "pandemic": [True] * 12,
            "hot": [v >= 2.0 for v in w],
            "cold": [v <= -2.0 for v in w],
            "wet": [v >= 1.0 for v in p],
            "dry": [v <= -1.0 for v in p],
        }
    )
    return frame


@pytest.fixture
def known_correlation_frame() -> pd.DataFrame:
    """Tiny frame with a hand-computed Pearson r = 0.8 (n = 4)."""
    return pd.DataFrame({"x": [1.0, 2.0, 3.0, 4.0], "y": [1.0, 3.0, 2.0, 4.0]})


@pytest.fixture
def tmp_data_source(tmp_path: Path) -> Path:
    """A tmp copy of the real data_source.json for the version-stamp test."""
    dest = tmp_path / "data_source.json"
    shutil.copy(ROOT / "data" / "data_source.json", dest)
    return dest


@pytest.fixture
def fixture_processed(tmp_path: Path) -> Path:
    """Minimal processed CSVs so make_all_charts runs on fixture data."""
    processed = tmp_path / "processed"
    processed.mkdir()
    summary_rows = []
    for pair in ("national", "california"):
        for weather_var in (
            "tmax_anomaly",
            "pcpn_anomaly",
            "tmax_yoy",
            "pcpn_yoy",
        ):
            for window in ("full", "ex_pandemic"):
                for lag in (-2, -1, 0, 1, 2):
                    summary_rows.append(
                        {
                            "pair": pair,
                            "kind": "correlation",
                            "weather_var": weather_var,
                            "window": window,
                            "lag": lag,
                            "r": 0.05,
                            "ci_low": -0.10,
                            "ci_high": 0.20,
                            "n": 60,
                            "spearman_rho": 0.04,
                            "flag": "",
                            "n_flagged": "",
                            "mean_flagged": "",
                            "mean_unflagged": "",
                            "diff": "",
                            "diff_ci_low": "",
                            "diff_ci_high": "",
                            "verdict": "",
                        }
                    )
        for flag in ("hot", "cold", "wet", "dry"):
            for window in ("full", "ex_pandemic"):
                summary_rows.append(
                    {
                        "pair": pair,
                        "kind": "flag",
                        "weather_var": "",
                        "window": window,
                        "lag": 0,
                        "r": "",
                        "ci_low": "",
                        "ci_high": "",
                        "n": 60,
                        "spearman_rho": "",
                        "flag": flag,
                        "n_flagged": 10,
                        "mean_flagged": 0.5,
                        "mean_unflagged": 0.3,
                        "diff": 0.2,
                        "diff_ci_low": -0.1,
                        "diff_ci_high": 0.5,
                        "verdict": "",
                    }
                )
        summary_rows.append(
            {
                "pair": pair,
                "kind": "decision",
                "weather_var": "",
                "window": "ex_pandemic",
                "lag": 0,
                "r": "",
                "ci_low": "",
                "ci_high": "",
                "n": 60,
                "spearman_rho": "",
                "flag": "",
                "n_flagged": "",
                "mean_flagged": "",
                "mean_unflagged": "",
                "diff": "",
                "diff_ci_low": "",
                "diff_ci_high": "",
                "verdict": "no weather signal strong enough to plan on",
            }
        )
    pd.DataFrame(summary_rows).to_csv(
        processed / "association_summary.csv", index=False
    )
    pair_rows = []
    for i in range(24):
        pair_rows.append(
            {
                "year_month": (
                    f"2022-{i % 12 + 1:02d}" if i < 12 else f"2023-{i % 12 + 1:02d}"
                ),
                "tmax": 60.0,
                "pcpn": 2.0,
                "tmax_anomaly": float(i % 3 - 1),
                "pcpn_anomaly": 0.0,
                "tmax_yoy": float(i % 3 - 1),
                "pcpn_yoy": 0.0,
                "sales": float(i % 5),
                "sales_level": 500000.0,
                "sales_mom_pct": float(i % 5),
                "sales_yoy_pct": float(i % 5),
                "pandemic": False,
                "hot": False,
                "cold": False,
                "wet": False,
                "dry": False,
            }
        )
    pd.DataFrame(pair_rows).to_csv(processed / "national_pair.csv", index=False)
    pd.DataFrame(pair_rows).to_csv(processed / "california_pair.csv", index=False)
    subsector_rows = []
    for series in ("total", "food_beverage_445", "clothing_448"):
        for weather_var in ("tmax_yoy", "pcpn_yoy"):
            for window in ("full", "ex_pandemic"):
                subsector_rows.append(
                    {
                        "series": series,
                        "weather_var": weather_var,
                        "window": window,
                        "r": 0.05,
                        "ci_low": -0.10,
                        "ci_high": 0.20,
                        "n": 24,
                        "spearman_rho": 0.04,
                    }
                )
    pd.DataFrame(subsector_rows).to_csv(
        processed / "subsector_correlations.csv", index=False
    )
    return processed


def write_json_fixture(path: Path, record: dict[str, object]) -> None:
    """Write a small JSON record (helper for the synthetic labelling test)."""
    path.write_text(json.dumps(record), encoding="utf-8")
