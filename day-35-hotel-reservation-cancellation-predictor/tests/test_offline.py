"""Offline rebuild from committed slim is byte-identical."""

from __future__ import annotations

import hashlib
from pathlib import Path

from src import data_pipeline

ROOT: Path = Path(__file__).resolve().parents[1]


def _hashes(folder: Path) -> dict[str, str]:
    return {
        path.name: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(folder.glob("*.csv"))
    }


def test_offline_rebuild_byte_identical(tmp_path: Path) -> None:
    slim = data_pipeline.read_slim(ROOT / "data" / "raw")
    data_pipeline.build_processed(slim, tmp_path)
    assert _hashes(tmp_path) == _hashes(ROOT / "data" / "processed")
