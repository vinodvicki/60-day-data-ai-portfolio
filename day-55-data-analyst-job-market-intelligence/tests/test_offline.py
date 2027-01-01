import hashlib
from pathlib import Path
from typing import Any

import pytest
from conftest import ROOT

from src.data_pipeline import build_all_tables, main, write_tables
from src.lexicon import LexiconEntry, ProfileEntry


def _hashes(directory: Path) -> dict[str, str]:
    return {
        path.name: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(directory.glob("*.csv"))
    }


def test_fixture_rebuild_byte_identical(
    tmp_path: Path,
    fixture_jobs: list[dict[str, Any]],
    lexicon: list[LexiconEntry],
    profile: list[ProfileEntry],
) -> None:
    tables, _info = build_all_tables(fixture_jobs, lexicon, profile)
    write_tables(tables, tmp_path / "first")
    tables_again, _info2 = build_all_tables(fixture_jobs, lexicon, profile)
    write_tables(tables_again, tmp_path / "second")
    assert _hashes(tmp_path / "first") == _hashes(tmp_path / "second")
    assert len(_hashes(tmp_path / "first")) == 9


@pytest.mark.skipif(
    not (ROOT / "data" / "raw" / "jobicy_snapshot.json").exists(),
    reason="raw cache absent in fresh CI; fixture determinism covers rebuild",
)
def test_real_offline_rebuild_byte_identical() -> None:
    processed = ROOT / "data" / "processed"
    before = _hashes(processed)
    assert len(before) == 9
    assert main(["--offline", "--root", str(ROOT)]) == 0
    assert _hashes(processed) == before
