"""Day 34 offline tests: byte-identical rebuild, no clobbering."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from src import data_pipeline as dp

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"


def _hashes(directory: Path) -> dict[str, str]:
    return {
        path.name: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(directory.glob("*.csv"))
    }


def test_offline_rebuild_byte_identical(tmp_path: Path) -> None:
    before = _hashes(PROCESSED)
    assert len(before) == 15
    record_before = hashlib.sha256(
        (ROOT / "data" / "data_source.json").read_bytes()
    ).hexdigest()
    assert dp.main(["--offline", "--output-dir", str(tmp_path)]) == 0
    after = _hashes(tmp_path)
    assert after == before
    record_after = hashlib.sha256(
        (ROOT / "data" / "data_source.json").read_bytes()
    ).hexdigest()
    assert record_after == record_before  # offline never clobbers the record


def test_use_cache_alias_byte_identical(tmp_path: Path) -> None:
    assert dp.main(["--use-cache", "--output-dir", str(tmp_path)]) == 0
    assert _hashes(tmp_path) == _hashes(PROCESSED)


def test_version_stamp_on_tmp_copy(data_source_copy: Path) -> None:
    record = json.loads(data_source_copy.read_text(encoding="utf-8"))
    assert record["version"] == "original"
    record["version"] = "stamped-different-version"
    dp.write_data_source(data_source_copy, record)
    reread = json.loads(data_source_copy.read_text(encoding="utf-8"))
    assert reread["version"] == "stamped-different-version"
    # The real record is untouched by the tmp stamp.
    real = json.loads((ROOT / "data" / "data_source.json").read_text(encoding="utf-8"))
    assert real.get("version") != "stamped-different-version"
