"""Extract round-trip, deterministic gzip, processed schema."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from src import data_pipeline, features


def test_deterministic_gzip_bytes(tmp_path: Path) -> None:
    frame = pd.DataFrame({"a": [1, 2], "b": ["x", "y"]})
    first = tmp_path / "first.csv.gz"
    second = tmp_path / "second.csv.gz"
    features.write_deterministic_gzip_csv(frame, first)
    features.write_deterministic_gzip_csv(frame, second)
    assert first.read_bytes() == second.read_bytes()
    loaded = pd.read_csv(first)
    assert list(loaded["b"]) == ["x", "y"]


def test_extract_write_read_round_trip(
    tmp_path: Path, interactions: pd.DataFrame
) -> None:
    description_counts = pd.DataFrame(
        {
            "quarter": ["2010Q1"],
            "stock_code": ["100A"],
            "description": ["RED MUG"],
            "line_count": [3],
        }
    )
    inventory = data_pipeline.write_extracts(interactions, description_counts, tmp_path)
    assert len(inventory) == 10
    loaded, descriptions = features.load_extracts(tmp_path)
    assert len(loaded) == len(interactions)
    assert descriptions["description"].tolist() == ["RED MUG"]


def test_processed_tables_schema() -> None:
    processed = features.PROCESSED_DIR
    expected = {
        "data_quality.csv",
        "basket_summary.csv",
        "split_summary.csv",
        "item_catalogue.csv",
        "validation_tuning.csv",
        "model_metrics.csv",
        "segment_metrics.csv",
        "per_customer_test_metrics.csv",
        "bootstrap_ci.csv",
        "cold_start_summary.csv",
        "demo_recommendations.csv",
        "related_items.csv",
        "model_meta.csv",
    }
    assert {p.name for p in processed.glob("*.csv")} == expected
    tuning = pd.read_csv(processed / "validation_tuning.csv")
    assert len(tuning) == 14  # popularity + 9 item-item + 4 ALS
    assert tuning.groupby("family")["selected"].sum().to_dict() == {
        "als": 1,
        "item_item": 1,
        "popularity": 0,
    }
    for name in expected:
        text = (processed / name).read_text(encoding="utf-8")
        assert "_version" not in text
        assert "generated_at" not in text
