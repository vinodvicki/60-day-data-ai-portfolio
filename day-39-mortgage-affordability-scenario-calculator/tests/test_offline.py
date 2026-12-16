"""Offline rebuild: byte-identical, data_source untouched."""

from __future__ import annotations

import hashlib
from pathlib import Path

from src import data_pipeline


def _hashes(root: Path) -> dict[str, str]:
    return {
        str(path.relative_to(root)): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted((root / "data" / "processed").glob("*.csv"))
    }


def test_offline_rebuild_byte_identical(root: Path) -> None:
    before = _hashes(root)
    source_before = (root / "data" / "data_source.json").read_bytes()
    data_pipeline.run_offline()
    assert _hashes(root) == before
    assert (root / "data" / "data_source.json").read_bytes() == source_before
