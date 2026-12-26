"""Offline rebuild: byte-identical, no network, provenance untouched."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest
from conftest import PROCESSED, RAW, ROOT

from src import data_pipeline


def _hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_offline_rebuild_byte_identical(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def forbidden(*args: object, **kwargs: object) -> None:
        raise AssertionError("network call during offline rebuild")

    monkeypatch.setattr(data_pipeline, "fetch_zip", forbidden)
    raw_copy = tmp_path / "ai4i2020.csv"
    raw_copy.write_bytes((RAW / "ai4i2020.csv").read_bytes())
    source_before = _hash(ROOT / "data" / "data_source.json")
    raw_before = _hash(RAW / "ai4i2020.csv")
    out_dir = tmp_path / "processed"
    data_pipeline.run_offline(raw_path=raw_copy, processed_dir=out_dir)
    for name in data_pipeline.PROCESSED_TABLES:
        assert _hash(out_dir / f"{name}.csv") == _hash(PROCESSED / f"{name}.csv"), name
    assert _hash(ROOT / "data" / "data_source.json") == source_before
    assert _hash(RAW / "ai4i2020.csv") == raw_before
    assert _hash(raw_copy) == raw_before
