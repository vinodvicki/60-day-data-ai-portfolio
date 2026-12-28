"""Offline rebuild from committed raw is byte-identical."""

from __future__ import annotations

import hashlib
from pathlib import Path

from src.data_pipeline import PROCESSED_DIR, main

EXPECTED_TABLES = {
    "ablation_summary",
    "anomaly_flags",
    "class_summary",
    "confusion_matrix",
    "cv_summary",
    "data_quality",
    "feature_associations",
    "model_meta",
    "model_metrics",
    "per_class_metrics",
    "permutation_importance",
    "process_associations",
    "split_summary",
    "test_predictions",
    "validation_predictions",
}


def _hashes(directory: Path) -> dict[str, str]:
    hashes = {}
    for path in sorted(directory.glob("*.csv")):
        raw = path.read_bytes()
        if path.stem == "model_meta":
            # *_version rows record the build environment (e.g. the exact
            # Python patch release differs between local and CI), not a
            # result; compare every other row byte-for-byte.
            raw = b"\n".join(
                line
                for line in raw.splitlines()
                if not line.split(b",", 1)[0].endswith(b"_version")
            )
        hashes[path.stem] = hashlib.sha256(raw).hexdigest()
    return hashes


def test_offline_rebuild_byte_identical() -> None:
    before = _hashes(PROCESSED_DIR)
    assert set(before) == EXPECTED_TABLES
    assert main(["--offline"]) == 0
    assert _hashes(PROCESSED_DIR) == before
