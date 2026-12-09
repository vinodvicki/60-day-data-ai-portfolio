"""Tests for src/make_charts.py — charts exist and are real images."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.data_pipeline import compute_hri, join_and_index
from src.make_charts import (
    chart_exposure_vs_vulnerability,
    chart_priority_map,
    make_all_charts,
)

EXPECTED_CHARTS = [
    "01_priority_map.png",
    "02_exposure_vs_vulnerability.png",
    "03_top20_priority.png",
    "04_summer_trend.png",
    "05_vulnerability_themes.png",
]


def _is_png(path: Path) -> bool:
    return path.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


def _write_fixture_processed(
    tmp_path: Path, risk: pd.DataFrame, annual: pd.DataFrame
) -> Path:
    processed = tmp_path / "data" / "processed"
    processed.mkdir(parents=True)
    risk.to_csv(processed / "county_risk.csv", index=False)
    top20 = risk.sort_values("hri", ascending=False).head(20)
    top20.to_csv(processed / "top20_priority.csv", index=False)
    annual.to_csv(processed / "summer_tmax_annual.csv", index=False)
    risk[["fips", "lon", "lat"]].to_csv(processed / "county_centroids.csv", index=False)
    return processed


def _two_county_risk() -> tuple[pd.DataFrame, pd.DataFrame]:
    risk = pd.DataFrame(
        {
            "fips": ["01001", "04027"],
            "county": ["Autauga County", "Yuma County"],
            "state": ["AL", "AZ"],
            "summer_mean_tmax": [85.0, 105.0],
            "baseline_summer_mean_tmax": [84.0, 103.0],
            "anomaly": [1.0, 2.0],
            "hot_months": [10, 140],
            "trend_per_decade": [0.4, 1.0],
            "annual_mean_max": [70.0, 87.0],
            "rpl_themes": [0.5, 0.99],
            "rpl_theme1": [0.5, 0.98],
            "rpl_theme2": [0.5, 0.97],
            "rpl_theme3": [0.5, 0.96],
            "rpl_theme4": [0.5, 0.98],
            "ep_age65": [15.0, 20.0],
            "ep_pov150": [20.0, 32.0],
            "ep_disabl": [12.0, 13.0],
            "ep_noveh": [5.0, 5.0],
            "ep_mobile": [10.0, 29.0],
            "ep_crowd": [2.0, 10.0],
            "ep_minrty": [30.0, 71.0],
            "ep_age17": [22.0, 25.0],
            "exposure_score": [0.3, 0.9],
            "hri": [0.4, 0.95],
            "tier": ["Low", "Very high"],
            "lon": [-86.5, -114.7],
            "lat": [32.5, 32.7],
        }
    )
    annual = pd.DataFrame(
        {
            "fips": ["01001", "01001", "04027", "04027"],
            "year": [1995, 2024, 1995, 2024],
            "summer_mean_tmax": [84.0, 86.0, 104.0, 106.0],
            "n_months": [3, 3, 3, 3],
        }
    )
    return risk, annual


def test_make_all_charts_produces_five_valid_pngs(
    tmp_path: Path, tiny_geojson: Path
) -> None:
    risk, annual = _two_county_risk()
    processed = _write_fixture_processed(tmp_path, risk, annual)
    raw = tmp_path / "data" / "raw"
    raw.mkdir(parents=True)
    (raw / "geojson-counties-fips.json").write_bytes(tiny_geojson.read_bytes())
    charts_dir = tmp_path / "outputs" / "charts"
    paths = make_all_charts(processed, charts_dir)
    assert [path.name for path in paths] == EXPECTED_CHARTS
    for path in paths:
        assert path.exists()
        assert _is_png(path)
        assert path.stat().st_size > 10_000


def test_priority_map_falls_back_to_tile_grid_without_geojson(
    tmp_path: Path,
) -> None:
    risk, annual = _two_county_risk()
    _write_fixture_processed(tmp_path, risk, annual)
    charts_dir = tmp_path / "outputs" / "charts"
    charts_dir.mkdir(parents=True)
    out = chart_priority_map(
        risk,
        tmp_path / "data" / "raw" / "geojson-counties-fips.json",  # absent
        risk[["fips", "lon", "lat"]],
        charts_dir / "01_priority_map.png",
    )
    assert out.exists()
    assert _is_png(out)
    assert out.stat().st_size > 10_000


def test_scatter_handles_empty_input(tmp_path: Path) -> None:
    risk, _ = _two_county_risk()
    empty = risk.iloc[0:0]
    out = chart_exposure_vs_vulnerability(
        empty, tmp_path / "02_exposure_vs_vulnerability.png"
    )
    assert out.exists()
    assert _is_png(out)


def test_join_and_index_produces_chartable_risk(
    tmax_frame: pd.DataFrame, svi_frame: pd.DataFrame
) -> None:
    from src.data_pipeline import build_exposure, build_vulnerability

    exposure, _ = build_exposure(tmax_frame)
    vulnerability, _ = build_vulnerability(svi_frame)
    risk, stats = join_and_index(exposure, vulnerability)
    assert len(risk) == 3
    assert stats["counties_joined"] == 3
    assert set(risk["tier"]) <= {
        "Very high",
        "High",
        "Moderate",
        "Low",
        "Very low",
    }


def test_compute_hri_on_fixture_risk_is_chartable(
    scored_frame: pd.DataFrame,
) -> None:
    risk, _ = compute_hri(scored_frame)
    assert risk["hri"].between(0.0, 1.0).all()
    assert risk["exposure_score"].between(0.0, 1.0).all()
