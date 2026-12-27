"""Pipeline loading, provenance and determinism tests."""

from __future__ import annotations

import gzip
import hashlib
import json

import pandas as pd
from conftest import RAW, ROOT

from src import data_pipeline


def test_raw_gzip_decompresses_to_recorded_csv() -> None:
    record = json.loads((ROOT / "data" / "data_source.json").read_text())
    gz_bytes = (RAW / "c2k_data_comma.csv.gz").read_bytes()
    csv_bytes = gzip.decompress(gz_bytes)
    assert len(csv_bytes) == record["csv_bytes"] == 1_145_229
    assert hashlib.sha256(csv_bytes).hexdigest() == record["csv_sha256"]
    assert len(gz_bytes) == record["gzip_bytes"] < 1_000_000
    assert record["dataset"]["licence"] == "CC BY 4.0"
    assert record["dataset"]["synthetic"] is False
    assert record["synthetic"] is False
    assert record["rows"] == 3942
    assert record["counts"]["late_positives"] == 1105


def test_load_raw_sorted_unique() -> None:
    df = data_pipeline.load_raw()
    assert len(df) == 3942
    assert df["nr"].is_unique
    assert df["nr"].is_monotonic_increasing
    assert len(df.columns) == 98


def test_data_quality_table(frame: pd.DataFrame) -> None:
    from src import features

    labels = features.build_labels(frame)
    table = data_pipeline.data_quality_table(frame, labels)
    checks = table.set_index("check")["value"]
    assert checks["rows"] == len(frame)
    assert checks["late_prevalence"] == labels["late"].mean()
