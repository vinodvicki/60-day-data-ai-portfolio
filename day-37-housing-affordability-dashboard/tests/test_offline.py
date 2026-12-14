"""Offline rebuild byte-identical; data_source.json untouched (plan §4)."""

from __future__ import annotations

import hashlib
import shutil
from pathlib import Path

from src import data_pipeline as dp


def _hashes(folder: Path) -> dict[str, str]:
    return {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(folder.glob("*.csv"))
    }


def test_offline_byte_identical(root: Path, tmp_path: Path) -> None:
    shutil.copytree(root / "data", tmp_path / "data")
    before = _hashes(tmp_path / "data" / "processed")
    source_before = (tmp_path / "data" / "data_source.json").read_bytes()
    dp.run_offline(tmp_path)
    assert _hashes(tmp_path / "data" / "processed") == before
    assert (tmp_path / "data" / "data_source.json").read_bytes() == source_before
