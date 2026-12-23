"""Offline rebuild: byte-identical processed, no network (plan S7)."""

from __future__ import annotations

import hashlib
import shutil
from pathlib import Path

import pytest

from src import data_pipeline as pipeline

ROOT = Path(__file__).resolve().parent.parent


def _hashes(directory: Path) -> dict[str, str]:
    return {
        path.name: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(directory.glob("*.csv"))
    }


def test_offline_rebuild_byte_identical(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    work = tmp_path / "day46"
    shutil.copytree(ROOT / "data", work / "data")

    def no_network(*args: object, **kwargs: object) -> None:
        raise AssertionError("network call during offline rebuild")

    monkeypatch.setattr(pipeline, "fetch_json", no_network)
    monkeypatch.setattr(pipeline.requests.Session, "get", no_network)

    before_processed = _hashes(work / "data" / "processed")
    before_source = (work / "data" / "data_source.json").read_bytes()
    outputs = pipeline.build_processed(work)
    assert len(outputs) == 15
    assert _hashes(work / "data" / "processed") == before_processed
    assert (work / "data" / "data_source.json").read_bytes() == before_source
