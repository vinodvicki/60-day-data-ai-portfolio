"""Offline rebuild must be byte-identical and not clobber provenance."""

from __future__ import annotations

import hashlib
from pathlib import Path

from conftest import PROCESSED, ROOT

from src import data_pipeline


def _hashes() -> dict[str, str]:
    return {
        path.name: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(PROCESSED.glob("*.csv"))
    }


def test_offline_rebuild_byte_identical() -> None:
    source_before = (ROOT / "data" / "data_source.json").read_bytes()
    before = _hashes()
    assert before, "processed tables must exist before offline test"
    df = data_pipeline.load_raw()
    data_pipeline.write_processed(data_pipeline.build_tables(df))
    assert _hashes() == before
    assert (ROOT / "data" / "data_source.json").read_bytes() == source_before


def test_processed_files_under_size_rule() -> None:
    total = 0
    for path in Path(ROOT / "data").rglob("*"):
        if path.is_file():
            assert path.stat().st_size < 1_000_000, path
            total += path.stat().st_size
    assert total < 5_000_000
