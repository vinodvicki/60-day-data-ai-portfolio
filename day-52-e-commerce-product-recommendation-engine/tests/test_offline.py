"""Offline rebuild from committed extracts is byte-identical."""

from __future__ import annotations

import hashlib
from pathlib import Path

from src import data_pipeline, features


def _hashes(directory: Path) -> dict[str, str]:
    return {
        path.name: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(directory.glob("*.csv"))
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
