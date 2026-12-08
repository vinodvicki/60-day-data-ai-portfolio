"""Offline reproducibility tests for Day 31 (Day 26 lessons).

- ``--offline`` rebuilds processed files from committed
  ``data/processed/pm25_daily.csv`` with no network; CSVs must match
  byte-identically (the pipeline rounds floats before writing, so a
  read-write round trip is byte-stable — verified at build time).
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

from src.data_pipeline import main, write_data_source

ROOT = Path(__file__).resolve().parents[1]
PROCESSED_DIR = ROOT / "data" / "processed"

CSV_FILES = [
    "pm25_daily.csv",
    "sites.csv",
    "site_scorecard.csv",
    "monthly_summary.csv",
    "aqi_category_summary.csv",
    "naive_baseline.csv",
]


def _snapshot_processed() -> dict[str, bytes]:
    return {name: (PROCESSED_DIR / name).read_bytes() for name in CSV_FILES}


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


def test_offline_rebuild_reproduces_processed_csvs_byte_identically() -> None:
    """--offline rebuild reproduces every processed CSV byte-identically."""
    before = _snapshot_processed()
    assert main(["--offline"]) == 0
    for name in CSV_FILES:
        after = (PROCESSED_DIR / name).read_bytes()
        assert before[name] == after, f"{name} differs after offline rebuild"


def test_offline_rebuild_reproduces_sqlite_by_content() -> None:
    """SQLite compared by content, not bytes (Day 26 lesson)."""
    before = _sqlite_content(PROCESSED_DIR / "pm25.sqlite")
    assert main(["--offline"]) == 0
    after = _sqlite_content(PROCESSED_DIR / "pm25.sqlite")
    assert before.keys() == after.keys()
    for table in before:
        assert before[table] == after[table], f"table {table} differs"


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
        record = {"source": "EPA AirData", "version": "1.0.0"}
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


def test_offline_rebuild_matches_live_frame() -> None:
    """The offline-rebuilt daily frame equals the committed one, row for row."""
    before = pd.read_csv(PROCESSED_DIR / "pm25_daily.csv")
    assert main(["--offline"]) == 0
    after = pd.read_csv(PROCESSED_DIR / "pm25_daily.csv")
    pd.testing.assert_frame_equal(before, after)
