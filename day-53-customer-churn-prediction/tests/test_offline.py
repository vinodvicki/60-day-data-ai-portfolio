"""Offline rebuild from the committed raw CSV is byte-identical."""

from __future__ import annotations

import hashlib
from pathlib import Path

from src import data_pipeline, features

ROOT = Path(__file__).resolve().parent.parent


def _hashes(directory: Path) -> dict[str, str]:
    return {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(directory.glob("*.csv"))
    }


def test_offline_rebuild_byte_identical(tmp_path: Path) -> None:
    committed = _hashes(ROOT / "data" / "processed")
    assert len(committed) == 16
    df = features.load_raw(str(ROOT / "data" / "raw" / "customer_churn.csv"))
    data_pipeline.build_all(
        df,
        processed_dir=tmp_path / "processed",
        data_source_path=tmp_path / "data_source.json",
    )
    rebuilt = _hashes(tmp_path / "processed")
    assert rebuilt == committed
