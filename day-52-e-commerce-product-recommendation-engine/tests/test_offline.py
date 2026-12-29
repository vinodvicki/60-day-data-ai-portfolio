"""Offline rebuild from committed extracts reproduces committed tables.

Twelve tables must rebuild byte-identically. ``validation_tuning.csv``
is compared with a numeric tolerance instead: its ALS/item-item scores
are floating-point reductions whose last printed digit can differ
across BLAS builds (observed on CI, run #725, where only that file
differed), while the selected configuration and every value to 1e-4
must still match exactly in substance.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import pandas as pd

from src import data_pipeline, features

TOLERANCE_FILE = "validation_tuning.csv"


def _hashes(directory: Path) -> dict[str, str]:
    return {
        path.name: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(directory.glob("*.csv"))
        if path.name != TOLERANCE_FILE
    }


def test_offline_rebuild_byte_identical(tmp_path: Path) -> None:
    interactions, description_counts = features.load_extracts(features.RAW_DIR)
    assert interactions["invoice_date"].max() < features.COHORT_END
    source_meta = data_pipeline.load_source_meta()
    tables = data_pipeline.build_processed(
        interactions, description_counts, source_meta
    )
    data_pipeline.write_processed(tables, tmp_path)
    assert _hashes(tmp_path) == _hashes(features.PROCESSED_DIR)

    rebuilt = pd.read_csv(tmp_path / TOLERANCE_FILE)
    committed = pd.read_csv(features.PROCESSED_DIR / TOLERANCE_FILE)
    assert list(rebuilt.columns) == list(committed.columns)
    assert len(rebuilt) == len(committed)
    for column in committed.columns:
        if committed[column].dtype.kind in "fc":
            pd.testing.assert_series_equal(
                rebuilt[column],
                committed[column],
                check_names=False,
                rtol=0,
                atol=1e-4,
            )
        else:
            pd.testing.assert_series_equal(
                rebuilt[column], committed[column], check_names=False
            )
