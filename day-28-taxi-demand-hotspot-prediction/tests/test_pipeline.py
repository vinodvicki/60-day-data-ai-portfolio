"""Day 28 pipeline tests: fetch record, cleaning, shape, offline rebuild."""

from __future__ import annotations

import hashlib
import json
import sqlite3
import subprocess
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
DATA_README = ROOT / "data" / "README.md"

DETERMINISTIC_CSVS = ["zones.csv", "zone_hour.csv", "hotspot_summary.csv"]
TOLERANCE_CSVS = ["forecasts.csv", "metrics.csv"]


def _load_record() -> dict:
    return json.loads((ROOT / "data" / "data_source.json").read_text())  # type: ignore[no-any-return]


def test_fetch_record_fields_present_and_live() -> None:
    """data_source.json records the live (non-synthetic) fetch."""
    record = _load_record()
    assert record["synthetic"] is False
    assert record["access_date"] == "2026-12-05"
    fetch = record["fetch"]["trips_parquet"]
    assert fetch["status"] == 200
    assert fetch["bytes"] == 67374896
    assert record["cleaning_counts"]["rows_loaded"] == 3876044
    assert record["dtypes"]["tpep_pickup_datetime"] == "datetime64[us]"
    assert record["dtypes"]["PULocationID"] == "int32"
    assert record["busiest_zone_hour"]["location_id"] == 79
    assert record["busiest_zone_hour"]["pickups"] == 794


def test_cleaning_counts() -> None:
    """Dropped-row counts: 0 nulls, 22 spillover, 5,280 zones 264/265."""
    counts = _load_record()["cleaning_counts"]
    assert counts["dropped_null_datetime_or_location"] == 0
    assert counts["dropped_outside_september"] == 22
    assert counts["dropped_zones_264_265"] == 5280
    assert counts["rows_kept"] == 3870742
    assert counts["zone_hour_rows"] == 100653


def test_no_excluded_zones_or_hours_in_zone_hour() -> None:
    """zone_hour.csv holds only zones 1-263 and only September hours."""
    zone_hour = pd.read_csv(PROCESSED / "zone_hour.csv")
    assert zone_hour["location_id"].between(1, 263).all()
    assert zone_hour["location_id"].isna().sum() == 0
    assert zone_hour["hour"].isna().sum() == 0
    hours = pd.to_datetime(zone_hour["hour"])
    assert hours.min() >= pd.Timestamp("2026-09-01", tz="America/New_York")
    assert hours.max() < pd.Timestamp("2026-10-01", tz="America/New_York")
    assert zone_hour["hour"].nunique() == 720
    assert int(zone_hour["pickups"].sum()) == 3870742


def test_is_holiday_only_on_labor_day() -> None:
    """is_holiday is 1 only for 2026-09-07 (Labor Day), 24 hours x zones present."""
    zone_hour = pd.read_csv(PROCESSED / "zone_hour.csv")
    holidays = zone_hour[zone_hour["is_holiday"] == 1]
    assert holidays["hour"].str.startswith("2026-09-07").all()
    assert holidays["hour"].nunique() == 24


def test_dropped_counts_in_data_readme_match_record() -> None:
    """data/README.md states the same dropped-row counts as data_source.json."""
    text = DATA_README.read_text()
    for token in ["3,876,044", "3,870,742", "5,280", "22"]:
        assert token in text, token


def _db_content(db_path: Path) -> dict:
    """Canonical DB content: schema + row multiset per table (not bytes)."""
    with sqlite3.connect(db_path) as conn:
        content: dict = {}
        tables = [
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
            )
        ]
        for table in tables:
            schema = conn.execute(f"PRAGMA table_info({table})").fetchall()
            rows = conn.execute(f"SELECT * FROM {table}").fetchall()
            content[table] = {
                "schema": [
                    (c[1], c[2], c[3], c[5]) for c in schema
                ],  # name, type, notnull, pk
                "rows": sorted(map(repr, rows)),
            }
        return content


def _assert_same_content(a: dict, b: dict) -> None:
    assert set(a) == set(b), "table sets differ"
    for table in a:
        assert a[table]["schema"] == b[table]["schema"], f"{table} schema differs"
        assert len(a[table]["rows"]) == len(b[table]["rows"]), f"{table} row count"
        assert a[table]["rows"] == b[table]["rows"], f"{table} rows differ"


def test_offline_rebuild_reproduces_processed_files(tmp_path: Path) -> None:
    """--offline rebuild: byte-identical deterministic CSVs, tolerance
    forecast CSVs, content-identical SQLite; data_source.json untouched."""
    record_before = (ROOT / "data" / "data_source.json").read_bytes()
    hashes_before = {
        name: hashlib.md5((PROCESSED / name).read_bytes()).hexdigest()
        for name in DETERMINISTIC_CSVS
    }
    forecasts_before = pd.read_csv(PROCESSED / "forecasts.csv")
    metrics_before = pd.read_csv(PROCESSED / "metrics.csv")
    db_before = _db_content(PROCESSED / "taxi_hotspots.sqlite")

    proc = subprocess.run(
        [sys.executable, "-m", "src.data_pipeline", "--offline"],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        timeout=600,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr[-2000:]

    assert (ROOT / "data" / "data_source.json").read_bytes() == record_before
    for name in DETERMINISTIC_CSVS:
        assert (
            hashlib.md5((PROCESSED / name).read_bytes()).hexdigest()
            == hashes_before[name]
        ), f"{name} changed on offline rebuild"
    for name, before in [
        ("forecasts.csv", forecasts_before),
        ("metrics.csv", metrics_before),
    ]:
        after = pd.read_csv(PROCESSED / name)
        assert len(after) == len(before), name
        numeric = before.select_dtypes("number").columns
        for col in numeric:
            diff = (after[col] - before[col]).abs()
            assert (diff <= 0.01).all(), f"{name}:{col} differs > 0.01"
    _assert_same_content(db_before, _db_content(PROCESSED / "taxi_hotspots.sqlite"))


def test_sqlite_version_stamp_does_not_change_content(tmp_path: Path) -> None:
    """Stamping a DIFFERENT libsqlite version into header bytes 96-99
    must not change the content comparison (plan §11 rule 3)."""
    db_path = PROCESSED / "taxi_hotspots.sqlite"
    raw = bytearray(db_path.read_bytes())
    current_version = int.from_bytes(raw[96:100], "big")
    other_version = 3046001 if current_version != 3046001 else 3045001
    assert other_version != current_version
    stamped = tmp_path / "stamped.sqlite"
    stamped.write_bytes(bytes(raw))
    with open(stamped, "r+b") as fh:
        fh.seek(96)
        fh.write(other_version.to_bytes(4, "big"))
    assert hashlib.md5(stamped.read_bytes()).hexdigest() != hashlib.md5(raw).hexdigest()
    _assert_same_content(_db_content(db_path), _db_content(stamped))


def test_sqlite_content_comparison_rejects_genuine_change(tmp_path: Path) -> None:
    """A changed value / dropped row must fail the content comparison."""
    db_path = PROCESSED / "taxi_hotspots.sqlite"
    changed = tmp_path / "changed.sqlite"
    changed.write_bytes(db_path.read_bytes())
    with sqlite3.connect(changed) as conn:
        conn.execute("UPDATE zone_hour SET pickups = pickups + 1 WHERE rowid = 1")
        conn.commit()
    try:
        _assert_same_content(_db_content(db_path), _db_content(changed))
    except AssertionError:
        pass
    else:
        raise AssertionError("content comparison missed a changed value")
    dropped = tmp_path / "dropped.sqlite"
    dropped.write_bytes(db_path.read_bytes())
    with sqlite3.connect(dropped) as conn:
        conn.execute("DELETE FROM metrics WHERE rowid = 1")
        conn.commit()
    try:
        _assert_same_content(_db_content(db_path), _db_content(dropped))
    except AssertionError:
        pass
    else:
        raise AssertionError("content comparison missed a dropped row")
