"""Offline rebuild: byte-identical processed output, no network."""

from __future__ import annotations

import hashlib
import shutil
from pathlib import Path

import pytest

from src import data_pipeline as pipeline


def _hashes(data_dir: Path) -> dict[str, str]:
    return {
        str(path.relative_to(data_dir)): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(data_dir.rglob("*"))
        if path.is_file()
    }


def test_offline_rebuild_byte_identical(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = pipeline.DATA
    target = tmp_path / "data"
    shutil.copytree(source, target)
    before = _hashes(target)

    def no_network(*args: object, **kwargs: object) -> None:
        raise AssertionError("offline mode must not fetch")

    monkeypatch.setattr(pipeline, "fetch_json", no_network)
    result = pipeline.run_offline(target)
    assert result["areas"] == 178
    after = _hashes(target)
    assert after == before  # processed, raw and data_source.json untouched
