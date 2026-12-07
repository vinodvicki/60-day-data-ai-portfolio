"""Offline reproducibility tests for Day 30 (Day 26 lessons).

- ``--offline`` rebuilds processed files from committed ``data/raw/``
  with no network; CSVs must match byte-identically or within a numeric
  tolerance of 1e-6 (documented here — float CSVs are never claimed
  byte-identical if they cannot be).
- SQLite is compared by content (row-for-row queries), never by bytes.
- An offline run must not clobber ``data_source.json`` (hash identical).
- The version-stamp test stamps a DIFFERENT version from the file's own
  on a tmp copy and asserts it lands; it never rewrites the real record.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
from pathlib import Path

import pandas as pd
import pytest

from src.data_pipeline import main, write_data_source

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
CSV_TOLERANCE = 1e-6

CSV_FILES = [
    "predictions.csv",
    "route_scorecard.csv",
    "stop_summary.csv",
    "hourly_summary.csv",
    "naive_baseline.csv",
]


def _raw_available() -> bool:
    return all(
        (RAW_DIR / f"mbta_predictions_snapshot_{i}.json").exists() for i in (1, 2, 3)
    )


def _snapshot_processed(tmp_path: Path) -> dict[str, pd.DataFrame]:
    snapshot: dict[str, pd.DataFrame] = {}
    for name in CSV_FILES:
        snapshot[name] = pd.read_csv(PROCESSED_DIR / name)
    return snapshot


def _frames_equal(left: pd.DataFrame, right: pd.DataFrame) -> None:
    """Compare two frames: exact for strings, tolerance 1e-6 for numerics."""
    assert list(left.columns) == list(right.columns)
    assert len(left) == len(right)
    for col in left.columns:
        if pd.api.types.is_numeric_dtype(left[col]):
            pd.testing.assert_series_equal(
                left[col].astype(float),
                right[col].astype(float),
                check_names=False,
                check_exact=False,
                rtol=CSV_TOLERANCE,
                atol=CSV_TOLERANCE,
            )
        else:
            pd.testing.assert_series_equal(
                left[col].astype(str), right[col].astype(str), check_names=False
            )


def _sqlite_content(db_path: Path) -> dict[str, list[tuple]]:
    with sqlite3.connect(db_path) as conn:
        tables = {
            row[0]
            for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
        }
        content: dict[str, list[tuple]] = {}
        for table in sorted(tables):
            cols = [r[1] for r in conn.execute(f"PRAGMA table_info({table})")]
            rows = conn.execute(
                f"SELECT * FROM {table} ORDER BY {', '.join(cols)}"
            ).fetchall()
            content[table] = rows
    return content


@pytest.mark.skipif(not _raw_available(), reason="raw snapshots not fetched yet")
def test_offline_rebuild_reproduces_processed_csvs(tmp_path: Path) -> None:
    """--offline rebuild reproduces every processed CSV (tolerance 1e-6)."""
    before = _snapshot_processed(tmp_path)
    assert main(["--offline"]) == 0
    for name in CSV_FILES:
        after = pd.read_csv(PROCESSED_DIR / name)
        _frames_equal(before[name], after)


@pytest.mark.skipif(not _raw_available(), reason="raw snapshots not fetched yet")
def test_offline_rebuild_reproduces_sqlite_by_content() -> None:
    """SQLite compared by content, not bytes (Day 26 lesson)."""
    before = _sqlite_content(PROCESSED_DIR / "delays.sqlite")
    assert main(["--offline"]) == 0
    after = _sqlite_content(PROCESSED_DIR / "delays.sqlite")
    assert before.keys() == after.keys()
    for table in before:
        assert before[table] == after[table], f"table {table} differs"


@pytest.mark.skipif(not _raw_available(), reason="raw snapshots not fetched yet")
def test_offline_does_not_clobber_data_source() -> None:
    """An offline rebuild leaves data_source.json byte-identical."""
    record_path = ROOT / "data" / "data_source.json"
    digest_before = hashlib.sha256(record_path.read_bytes()).hexdigest()
    assert main(["--offline"]) == 0
    digest_after = hashlib.sha256(record_path.read_bytes()).hexdigest()
    assert digest_before == digest_after


def test_version_stamp_uses_different_version(tmp_path: Path) -> None:
    """Stamp a DIFFERENT version from the file's own on a tmp copy.

    The test operates on a tmp copy of data_source.json and stamps a
    version string different from the file's recorded version, asserting
    the stamp lands; it never rewrites data/data_source.json in place.
    """
    real_path = ROOT / "data" / "data_source.json"
    if real_path.exists():
        record = json.loads(real_path.read_text(encoding="utf-8"))
    else:
        record = {"source": "MBTA V3 API", "version": "1.0.0"}
    original_version = str(record.get("version", "1.0.0"))
    stamped_version = original_version + "-test-stamp"
    assert stamped_version != original_version
    tmp_copy = tmp_path / "data_source.json"
    record["version"] = stamped_version
    write_data_source(tmp_copy, record)
    written = json.loads(tmp_copy.read_text(encoding="utf-8"))
    assert written["version"] == stamped_version
    if real_path.exists():
        current = json.loads(real_path.read_text(encoding="utf-8"))
        assert str(current.get("version", "1.0.0")) == original_version
