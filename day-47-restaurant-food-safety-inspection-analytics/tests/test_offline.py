"""Offline rebuild: byte-identical, no network, provenance untouched."""

from __future__ import annotations

import hashlib
import shutil
from pathlib import Path
from typing import Any

import pytest

from src import data_pipeline as pipeline

ROOT = Path(__file__).resolve().parent.parent


def _hashes(directory: Path) -> dict[str, str]:
    return {
        path.name: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(directory.iterdir())
        if path.is_file()
    }


def test_offline_rebuild_byte_identical(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = tmp_path / "day47"
    shutil.copytree(ROOT / "data" / "raw", root / "data" / "raw")
    (root / "data").mkdir(parents=True, exist_ok=True)
    shutil.copy(ROOT / "data" / "data_source.json", root / "data")

    def no_network(*args: Any, **kwargs: Any) -> Any:
        raise AssertionError("network call attempted in offline mode")

    monkeypatch.setattr(pipeline, "fetch_json", no_network)
    outputs = pipeline.build_processed(root)
    assert len(outputs) == 18
    first = _hashes(root / "data" / "processed")
    source_before = (root / "data" / "data_source.json").read_bytes()
    pipeline.build_processed(root)
    second = _hashes(root / "data" / "processed")
    assert first == second  # byte-identical, gzip included
    assert (root / "data" / "data_source.json").read_bytes() == source_before
    # And identical to the committed processed files.
    committed = _hashes(ROOT / "data" / "processed")
    assert first == committed


def test_main_offline_uses_no_network(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = tmp_path / "day47"
    shutil.copytree(ROOT / "data" / "raw", root / "data" / "raw")
    shutil.copy(ROOT / "data" / "data_source.json", root / "data")

    def no_network(*args: Any, **kwargs: Any) -> Any:
        raise AssertionError("network call attempted in offline mode")

    monkeypatch.setattr(pipeline, "fetch_json", no_network)
    monkeypatch.setattr(pipeline, "ROOT", root)
    assert pipeline.main(["--offline"]) == 0
    assert (root / "data" / "processed" / "monthly_trend.csv").exists()
