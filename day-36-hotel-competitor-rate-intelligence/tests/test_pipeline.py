"""Pipeline anchors, slim extract, audit, Power BI facts, synthetic refusal."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest

from src import data_pipeline


def test_slim_extract_shape_and_columns(root: Path, slim: pd.DataFrame) -> None:
    assert list(slim.columns) == data_pipeline.SLIM_COLUMNS
    assert len(slim.columns) == 14
    assert len(slim) == 119_390
    for dropped in ("country", "agent", "company", "assigned_room_type"):
        assert dropped not in slim.columns
    for year in (2015, 2016, 2017):
        part = root / "data" / "raw" / f"bookings_slim_{year}.csv.gz"
        assert part.exists() and part.stat().st_size < 1_000_000
    data_bytes = sum(
        path.stat().st_size for path in (root / "data").rglob("*") if path.is_file()
    )
    assert data_bytes < 5_000_000
    assert not (root / "data" / "raw" / "hotels.csv").exists()


def test_data_source_provenance(root: Path) -> None:
    source = json.loads((root / "data" / "data_source.json").read_text())
    assert source["synthetic"] is False
    assert source["rows"] == 119_390 and source["columns"] == 32
    assert source["bytes"] == 16_855_599
    assert len(source["sha256"]) == 64
    assert "CC BY 4.0" in source["citation"]
    anchors = source["anchors"]
    assert anchors["by_hotel"] == {"Resort Hotel": 40_060, "City Hotel": 79_330}
    assert anchors["by_status"]["Check-Out"] == 75_166
    assert anchors["meal_undefined"] == 1169


def test_cleaning_audit(processed: dict[str, pd.DataFrame]) -> None:
    audit = processed["cleaning_audit"]

    def value(hotel: str, population: str, metric: str) -> float:
        row = audit[
            (audit["hotel"] == hotel)
            & (audit["population"] == population)
            & (audit["metric"] == metric)
        ]
        assert len(row) == 1, (hotel, population, metric)
        return float(row["value"].iloc[0])

    assert value("Combined", "realised", "total_bookings") == 75_166
    assert value("Combined", "realised", "eligible_bookings") == 73_419
    assert value("Combined", "realised", "excluded_combined_bookings") == 1747
    assert value("Combined", "booked", "excluded_adr_over_1000_bookings") == 1
    assert value("Combined", "realised", "excluded_adr_over_1000_bookings") == 0
    # Cross-tab cells sum to the population total (overlaps never double-counted).
    for hotel in ("Resort Hotel", "City Hotel"):
        cells = audit[
            (audit["hotel"] == hotel)
            & (audit["population"] == "realised")
            & audit["metric"].str.startswith("crosstab_")
        ]
        assert len(cells) == 8
        assert cells["value"].sum() == value(hotel, "realised", "total_bookings")
    # Include-adr<=0 sensitivity is published and below headline ADR.
    for hotel in ("Resort Hotel", "City Hotel"):
        sensitivity = value(hotel, "realised", "adr_including_nonpositive_sensitivity")
        headline = value(hotel, "realised", "headline_realised_adr")
        assert sensitivity < headline
    assert value("All", "all", "meal_undefined_bookings") == 1169
    assert value("All", "all", "exact_duplicate_rows_kept") == 31_994


def test_processed_file_set(root: Path) -> None:
    names = tuple(
        sorted(path.name for path in (root / "data" / "processed").glob("*.csv"))
    )
    assert names == tuple(sorted(data_pipeline.PROCESSED_FILES))
    assert len(names) == 13


def test_powerbi_facts(processed: dict[str, pd.DataFrame]) -> None:
    fact = processed["powerbi_fact_rate_monthly"]
    assert set(fact["population"]) == {"realised", "booked"}
    assert "realised_adr" not in fact.columns  # additive sums only
    realised = fact[fact["population"] == "realised"]
    adr = realised["sum_adr_nights"].sum() / realised["room_nights"].sum()
    assert adr == pytest.approx(103.0541, abs=1e-3)
    assert int(realised["eligible_bookings"].sum()) == 73_419
    forecast_fact = processed["powerbi_fact_forecast_monthly"]
    assert "backtest_pooled_mape_pct" in forecast_fact.columns
    assert forecast_fact["is_forecast"].sum() == 16


def test_synthetic_refuses_to_clobber(root: Path, tmp_path: Path) -> None:
    with pytest.raises(RuntimeError, match="refuses to clobber"):
        data_pipeline.write_synthetic(root, None)
    out = data_pipeline.write_synthetic(root, tmp_path)
    assert out.exists()
    payload = json.loads(out.read_text())
    assert payload["synthetic"] is True and payload["seed"] == 42
