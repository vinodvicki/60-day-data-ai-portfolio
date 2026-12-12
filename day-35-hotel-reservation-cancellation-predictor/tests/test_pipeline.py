"""Pipeline anchors, slim schema, cleaning audit, synthetic fallback."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from src import data_pipeline, features

ROOT: Path = Path(__file__).resolve().parents[1]


def test_slim_anchors(slim: pd.DataFrame) -> None:
    assert len(slim) == 119_390
    assert slim["hotel"].value_counts().to_dict() == {
        "Resort Hotel": 40_060,
        "City Hotel": 79_330,
    }
    assert int(slim["is_canceled"].sum()) == 44_224
    assert slim["reservation_status"].value_counts().to_dict() == {
        "Check-Out": 75_166,
        "Canceled": 43_017,
        "No-Show": 1_207,
    }


def test_slim_schema_drops_leaky_and_identity_columns(slim: pd.DataFrame) -> None:
    assert list(slim.columns) == data_pipeline.SLIM_COLUMNS
    for dropped in data_pipeline.DROPPED_COLUMNS:
        assert dropped not in slim.columns


def test_arrival_window(slim: pd.DataFrame) -> None:
    dates = pd.to_datetime(slim["arrival_date"])
    assert dates.min() == pd.Timestamp("2015-07-01")
    assert dates.max() == pd.Timestamp("2017-08-31")


def test_slim_parts_under_size_caps() -> None:
    parts = sorted((ROOT / "data" / "raw").glob("bookings_slim_*.csv.gz"))
    assert len(parts) == 3
    for part in parts:
        assert part.stat().st_size < 1_000_000
    data_total = sum(
        path.stat().st_size
        for path in (ROOT / "data").rglob("*")
        if path.is_file() and path.name != "hotels.csv"
    )
    assert data_total < 5_000_000


def test_cleaning_audit_matches_frame(slim: pd.DataFrame) -> None:
    audit = features.cleaning_audit(slim).set_index("item")["count"]
    assert audit["rows"] == 119_390
    assert audit["adr_nonpositive"] == int((slim["adr"] <= 0).sum())
    nights = slim["stays_in_weekend_nights"] + slim["stays_in_week_nights"]
    assert audit["zero_night_bookings"] == int((nights == 0).sum())


def test_feature_engineering_clips_and_derives(featured: pd.DataFrame) -> None:
    assert featured["adr_clipped"].max() <= 1000.0
    assert featured["adr_clipped"].min() >= 0.0
    assert featured["adults"].max() <= 10
    assert (featured["nights"] >= 0).all()
    assert (
        featured["lead_time_band"]
        .isin(["0-7", "8-30", "31-90", "91-180", "181-365", "366+"])
        .all()
    )


def test_lead_time_band_edges() -> None:
    assert features.lead_time_band(0) == "0-7"
    assert features.lead_time_band(7) == "0-7"
    assert features.lead_time_band(8) == "8-30"
    assert features.lead_time_band(366) == "366+"


def test_synthetic_fallback_schema_and_refusal(tmp_path: Path) -> None:
    synthetic = data_pipeline.synthetic_slim(rows=200)
    assert list(synthetic.columns) == data_pipeline.SLIM_COLUMNS
    with pytest.raises(SystemExit):
        data_pipeline.main(["--synthetic"])
    assert data_pipeline.main(["--synthetic", "--output-dir", str(tmp_path)]) == 0
