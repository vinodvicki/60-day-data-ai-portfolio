"""Committed-data schemas, sizes, leakage and provenance smoke checks."""

from __future__ import annotations

import hashlib
import importlib
import json

import pandas as pd
from conftest import PROCESSED, RAW, ROOT

from src import features


def read(name: str) -> pd.DataFrame:
    return pd.read_csv(PROCESSED / f"{name}.csv")


def test_processed_row_counts() -> None:
    assert len(read("split_summary")) == 3
    assert len(read("model_metrics")) == 12
    assert len(read("alert_budget")) == 12
    assert len(read("per_mode_recall")) == 15
    assert len(read("priority_list")) == 50
    assert len(read("test_predictions")) == 2000
    assert len(read("validation_predictions")) == 2000
    assert len(read("calibration_bins")) == 20


def test_priority_list_invariants() -> None:
    priority = read("priority_list")
    assert list(priority["rank"]) == list(range(1, 51))
    assert priority["risk_score"].is_monotonic_decreasing
    test_udis = set(read("test_predictions")["UDI"])
    assert set(priority["UDI"]) <= test_udis
    assert "Product ID" in priority.columns


def test_no_leakage_in_feature_lists() -> None:
    for columns in (features.RAW_FEATURE_COLUMNS, features.ENGINEERED_FEATURE_COLUMNS):
        features.assert_no_leakage(columns)
    preds = read("test_predictions")
    score_cols = [c for c in preds.columns if c.startswith("score_")]
    assert len(score_cols) == 3


def test_app_imports_without_side_effects() -> None:
    module = importlib.import_module("src.app")
    assert "synthetic" in module.HEADLINE_CAVEAT.lower()


def test_data_sizes_and_gitignore() -> None:
    total = 0
    for path in (ROOT / "data").rglob("*"):
        if path.is_file():
            assert path.stat().st_size < 1_000_000, path
            total += path.stat().st_size
    assert total < 5_000_000
    gitignore = (ROOT / ".gitignore").read_text()
    assert "data/" not in gitignore


def test_raw_sha_matches_source_record() -> None:
    record = json.loads((ROOT / "data" / "data_source.json").read_text())
    raw = (RAW / "ai4i2020.csv").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == record["csv_sha256"]
    assert len(raw) == record["csv_bytes"] == 522048
    assert record["counts"]["failure_positives"] == 339
