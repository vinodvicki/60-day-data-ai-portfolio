"""Offline rebuild from committed slim is byte-identical (plan §3)."""

from __future__ import annotations

import hashlib
import shutil
from pathlib import Path

from src import data_pipeline


def _hashes(root: Path) -> dict[str, str]:
    return {
        name: hashlib.sha256(
            (root / "data" / "processed" / name).read_bytes()
        ).hexdigest()
        for name in data_pipeline.PROCESSED_FILES
    }


def test_offline_rebuild_byte_identical(root: Path, tmp_path: Path) -> None:
    for year in (2015, 2016, 2017):
        target = tmp_path / "data" / "raw" / f"bookings_slim_{year}.csv.gz"
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(root / "data" / "raw" / f"bookings_slim_{year}.csv.gz", target)
    shutil.copy(
        root / "data" / "data_source.json", tmp_path / "data" / "data_source.json"
    )
    data_pipeline.run_offline(tmp_path)
    assert _hashes(tmp_path) == _hashes(root)
