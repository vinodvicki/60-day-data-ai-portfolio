"""Offline rebuild: byte-identical processed CSVs, no network, no clobber."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest
import requests

from src.data_pipeline import PROCESSED_FILES, main, run_offline

ROOT = Path(__file__).resolve().parent.parent


def _hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_offline_rebuild_byte_identical(tmp_path: Path) -> None:
    run_offline(tmp_path)
    for name in PROCESSED_FILES:
        assert _hash(tmp_path / name) == _hash(ROOT / "data" / "processed" / name), name


def test_offline_does_not_clobber_data_source(tmp_path: Path) -> None:
    before = _hash(ROOT / "data" / "data_source.json")
    assert main(["--offline", "--output-dir", str(tmp_path)]) == 0
    assert _hash(ROOT / "data" / "data_source.json") == before


def test_offline_makes_no_network_calls(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def blocked(*args: object, **kwargs: object) -> None:
        raise AssertionError("network call attempted in offline mode")

    monkeypatch.setattr(requests, "get", blocked)
    frames = run_offline(tmp_path)
    assert len(frames["daily_solar.csv"]) > 1000
