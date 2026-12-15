"""Provenance, slim extract and pipeline unit tests (plan §3)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import pandas as pd
import pytest
import requests

from src import data_pipeline, features


def test_slim_extract_shape_and_no_identifiers(
    root: Path, raw_slim: pd.DataFrame
) -> None:
    slim = root / "data" / "raw" / "ames_housing_slim.txt"
    assert slim.stat().st_size < 1_000_000
    header = slim.read_text().splitlines()[0].split("\t")
    assert header == list(features.SLIM_COLUMNS)
    assert "PID" not in header and "Order" not in header
    assert len(raw_slim) == 2930
    assert not (root / "data" / "raw" / "ames_housing_source.txt").exists()


def test_data_source_provenance(root: Path) -> None:
    provenance = json.loads((root / "data" / "data_source.json").read_text())
    assert provenance["synthetic"] is False
    assert provenance["source_bytes"] == 960_807
    assert provenance["source_sha256"] == data_pipeline.SOURCE_SHA256
    slim = root / "data" / "raw" / "ames_housing_slim.txt"
    payload = slim.read_bytes()
    assert provenance["slim_bytes"] == len(payload)
    assert provenance["slim_sha256"] == hashlib.sha256(payload).hexdigest()
    assert provenance["slim_rows"] == 2930
    assert provenance["primary_rows"] == 2925


def test_processed_schemas(processed: dict[str, pd.DataFrame]) -> None:
    assert list(processed["model_comparison"].columns) == [
        "model",
        "role",
        "target_transform",
        "is_winner",
        "n",
        "mae_usd",
        "rmse_usd",
        "mape_pct",
        "median_ape_pct",
        "bias_usd",
        "bias_pct",
        "within_10_pct",
        "within_20_pct",
        "r2",
        "rmsle",
    ]
    assert list(processed["error_by_band"].columns) == [
        "model",
        "price_band",
        "band_low_usd",
        "band_high_usd",
        "n",
        "share_pct",
        "median_actual_usd",
        "mae_usd",
        "rmse_usd",
        "mape_pct",
        "median_ape_pct",
        "bias_usd",
        "bias_pct",
        "within_10_pct",
        "within_20_pct",
    ]
    assert list(processed["oof_predictions"].columns) == [
        "record_index",
        "actual_price_usd",
        "price_band",
        "neighborhood",
        "sale_condition",
        "yr_sold",
        "gr_liv_area",
        "overall_qual",
        "pred_median_baseline_usd",
        "pred_sqft_baseline_usd",
        "pred_ridge_usd",
        "pred_random_forest_usd",
        "pred_hist_gradient_boosting_usd",
        "pred_hgb_raw_usd",
        "pred_winner_usd",
        "residual_winner_usd",
        "abs_error_winner_usd",
        "ape_winner_pct",
    ]
    assert len(processed["permutation_importance"]) == 76
    assert len(processed["sensitivity_results"]) == 12
    assert len(processed["excluded_outliers"]) == 5
    assert (processed["excluded_outliers"]["gr_liv_area"] > 4000).all()
    assert len(processed["feature_dictionary"]) == 80
    for frame in processed.values():
        assert "PID" not in frame.columns
        assert "Order" not in frame.columns


def test_slim_bytes_drops_identifiers() -> None:
    header = "\t".join(features.SOURCE_COLUMNS)
    row = "\t".join(["1", "999"] + ["x"] * 80)
    payload = f"{header}\n{row}\n".encode()
    slim = data_pipeline.slim_bytes(payload).decode()
    lines = slim.splitlines()
    assert lines[0].split("\t") == list(features.SLIM_COLUMNS)
    assert lines[1].split("\t") == ["x"] * 80
    assert slim.endswith("\n")


def test_verify_source_rejects_drift() -> None:
    with pytest.raises(ValueError, match="bytes"):
        data_pipeline.verify_source(b"short")


def test_fetch_source_retries_then_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = {"n": 0}

    def failing_get(*args: Any, **kwargs: Any) -> Any:
        calls["n"] += 1
        raise requests.ConnectionError("down")

    monkeypatch.setattr(data_pipeline.requests, "get", failing_get)
    monkeypatch.setattr(data_pipeline.time, "sleep", lambda _: None)
    with pytest.raises(RuntimeError, match="unreachable"):
        data_pipeline.fetch_source("https://example.invalid/x", attempts=3)
    assert calls["n"] == 3
