"""Offline rebuild is byte-identical and leaves provenance untouched."""

from __future__ import annotations

import hashlib
from pathlib import Path

from src import data_pipeline


def _hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_offline_rebuild_byte_identical(root: Path, tmp_path: Path) -> None:
    provenance = root / "data" / "data_source.json"
    before = _hash(provenance)
    result = data_pipeline.build_processed(
        root / "data" / "raw" / "ames_housing_slim.txt", tmp_path
    )
    assert result["n_primary"] == 2925
    committed = root / "data" / "processed"
    for path in sorted(committed.glob("*.csv")):
        rebuilt = tmp_path / path.name
        assert rebuilt.exists(), path.name
        assert rebuilt.read_bytes() == path.read_bytes(), path.name
    assert _hash(provenance) == before
