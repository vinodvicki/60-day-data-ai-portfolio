"""Smoke tests: app imports, KPI values finite, paths resolve."""

from __future__ import annotations

import json
import math
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent


def test_app_imports_without_running() -> None:
    from src import app

    assert app.PROCESSED == ROOT / "data/processed"
    assert callable(app.main)


def test_kpi_values_finite(
    coverage: pd.DataFrame, ranking: pd.DataFrame, metrics: pd.DataFrame
) -> None:
    assert math.isfinite(float(coverage["benchmark_ports_per_1000_ev"].iloc[0]))
    assert int(coverage["shortfall_ports"].sum()) > 0
    assert ranking["priority_rank"].min() == 1
    assert ranking["priority_rank"].max() == 39
    winner = metrics[metrics["is_winner"].astype(str).str.lower() == "true"]
    assert len(winner) == 1
    assert math.isfinite(float(winner["wape_pct"].iloc[0]))


def test_geojson_has_39_counties() -> None:
    geojson = json.loads((ROOT / "data/raw/wa_county_boundaries.geojson").read_text())
    assert len(geojson["features"]) == 39
    names = {f["properties"]["NAME"] for f in geojson["features"]}
    assert "King County" in names


def test_holdout_split_chronological(state_monthly: pd.DataFrame) -> None:
    predictions = pd.read_csv(ROOT / "data/processed/holdout_predictions.csv")
    assert predictions["date"].min() == "2024-01-31"
    assert predictions["date"].max() == "2026-11-30"
    assert len(state_monthly) == 119  # 84 train + 35 test
