"""Day 29 pipeline tests: fetch record, cleaning, shape, offline rebuild."""

from __future__ import annotations

import json
import sqlite3
import struct
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
DATA_README = ROOT / "data" / "README.md"
DB = PROCESSED / "crashes.sqlite"

DETERMINISTIC_CSVS = [
    "monthly_counts.csv",
    "hourly_counts.csv",
    "dow_counts.csv",
    "borough_counts.csv",
    "top_streets.csv",
    "factors.csv",
    "vehicles.csv",
    "severity_summary.csv",
]
TOLERANCE_CSVS = ["hotspot_cells.csv"]

IGNORED_RAW = {
    "raw/crashes.json",
    "raw/borough_boundaries.json",
    "raw/crashes_synthetic.json",
}


def _load_record() -> dict:
    return json.loads((ROOT / "data" / "data_source.json").read_text())  # type: ignore[no-any-return]


def test_fetch_record_fields_present_and_window_matches_c6() -> None:
    """data_source.json records the fetch; window ends at max(crash_date)."""
    record = _load_record()
    for field in [
        "source",
        "dataset_page",
        "api_endpoint",
        "access_date",
        "data_as_of",
        "window_start",
        "window_end",
        "max_crash_date",
        "synthetic",
        "fetch",
        "cleaning_counts",
        "total_crashes",
        "populated_cells",
        "unspecified_factor_share_pct",
        "borough_geo",
    ]:
        assert field in record, field
    assert record["data_as_of"] == record["max_crash_date"]
    assert record["window_end"] == record["max_crash_date"]
    start = pd.Timestamp(record["window_start"])
    end = pd.Timestamp(record["window_end"])
    assert (end - start).days == 364
    assert record["total_crashes"] == record["cleaning_counts"]["rows_kept"]
    if record["synthetic"]:
        assert record["seed"] == 42
        assert (ROOT / "data" / "raw" / "crashes_synthetic.json").exists()
    else:
        assert record["seed"] is None
        assert record["fetch"]["rows_fetched"] >= record["total_crashes"]


def test_cleaning_counts_consistent() -> None:
    """Dropped rows + kept rows reconcile with rows fetched."""
    counts = _load_record()["cleaning_counts"]
    dropped = (
        counts["dropped_outside_window"]
        + counts["dropped_duplicate_collision_id"]
        + counts["dropped_null_collision_id"]
        + counts["dropped_unparseable_crash_time"]
        + counts["dropped_unparseable_crash_date"]
    )
    assert counts["rows_fetched"] - dropped == counts["rows_kept"]
    assert counts["rows_missing_coordinates"] <= counts["rows_kept"]
    assert counts["rows_blank_borough"] <= counts["rows_kept"]


def test_pinned_live_counts() -> None:
    """Verified live-fetch figures (pinned, Day 28 practice)."""
    record = _load_record()
    if record["synthetic"]:
        pytest.skip("synthetic fallback: live counts do not apply")
    counts = record["cleaning_counts"]
    assert record["total_crashes"] == 84509
    assert counts["rows_fetched"] == 84509
    assert counts["rows_kept"] == 84509
    assert (
        counts["rows_missing_coordinates"] == 2570
    )  # 595 NULL + 1,975 "0" placeholders
    assert counts["rows_zero_coordinates"] == 1975
    assert counts["rows_blank_borough"] == 2671
    assert counts["unspecified_factor_rows"] == 52945
    assert counts["dropped_duplicate_collision_id"] == 0
    assert record["populated_cells"] == 905
    assert record["hotspot_cells"] == 46
    assert record["unspecified_factor_share_pct"] == 62.65


def test_no_blank_borough_or_bad_hours() -> None:
    """No blank borough in borough_counts.csv; no hour outside 0-23."""
    borough = pd.read_csv(PROCESSED / "borough_counts.csv")
    assert borough["borough"].isna().sum() == 0
    assert (borough["borough"].astype(str).str.strip() != "").all()
    assert set(borough["borough"]) <= {
        "Manhattan",
        "Brooklyn",
        "Queens",
        "Bronx",
        "Staten Island",
        "Unknown",
    }
    hourly = pd.read_csv(PROCESSED / "hourly_counts.csv")
    assert hourly["hour_of_day"].between(0, 23).all()
    monthly = pd.read_csv(PROCESSED / "monthly_counts.csv")
    assert monthly["month"].isna().sum() == 0
    dow = pd.read_csv(PROCESSED / "dow_counts.csv")
    assert dow["dow"].tolist() == list(range(7))


def test_aggregate_shapes() -> None:
    """Frozen aggregate shapes: 48 hourly, 7 dow, 6 borough, 10s.

    monthly_counts.csv has 13 rows, not 12: the 12-month window
    (2025-12-03 → 2026-12-02) touches 13 calendar months — Dec 2025
    and Dec 2026 are 29-day and 2-day stubs. Dropping the stub would
    break the monthly-sums-equal-total invariant, so all 13 calendar
    months are kept (plan §4's "12 rows" assumes month-aligned
    windows; see data/README.md).
    """
    assert len(pd.read_csv(PROCESSED / "monthly_counts.csv")) == 13
    assert len(pd.read_csv(PROCESSED / "hourly_counts.csv")) == 48
    assert len(pd.read_csv(PROCESSED / "dow_counts.csv")) == 7
    assert len(pd.read_csv(PROCESSED / "borough_counts.csv")) == 6
    assert len(pd.read_csv(PROCESSED / "top_streets.csv")) == 10
    assert len(pd.read_csv(PROCESSED / "factors.csv")) == 10
    assert len(pd.read_csv(PROCESSED / "vehicles.csv")) == 10
    assert len(pd.read_csv(PROCESSED / "severity_summary.csv")) == 4
    hotspots = pd.read_csv(PROCESSED / "hotspot_cells.csv")
    assert len(hotspots) == _load_record()["populated_cells"]
    assert len(hotspots) <= 1295
    # Frozen §4 column order (stage 2b): per-cell severity sits after crashes.
    assert list(hotspots.columns) == [
        "cell_lat",
        "cell_lon",
        "crashes",
        "persons_injured",
        "persons_killed",
        "zscore",
        "is_hotspot",
        "top_street",
    ]
    assert hotspots["persons_injured"].dtype.kind == "i"
    assert hotspots["persons_killed"].dtype.kind == "i"
    assert (hotspots["persons_injured"] >= 0).all()
    assert (hotspots["persons_killed"] >= 0).all()


def test_monthly_totals_match_record() -> None:
    """Monthly crash sums equal the data_source.json total."""
    monthly = pd.read_csv(PROCESSED / "monthly_counts.csv")
    assert int(monthly["crashes"].sum()) == _load_record()["total_crashes"]


def test_dropped_counts_in_data_readme_match_record() -> None:
    """data/README.md states the same counts as data_source.json."""
    record = _load_record()
    text = DATA_README.read_text()
    total = record["total_crashes"]
    assert f"{total:,}" in text
    assert f"{record['cleaning_counts']['rows_missing_coordinates']:,}" in text
    assert record["window_start"] in text
    assert record["window_end"] in text
    assert record["max_crash_date"] in text


def test_data_sizes_within_limits() -> None:
    """Every processed file < 1 MB; committed data/ total < 5 MB (rule C5)."""
    total = 0
    for path in sorted((ROOT / "data").rglob("*")):
        if not path.is_file():
            continue
        rel = str(path.relative_to(ROOT / "data"))
        if rel in IGNORED_RAW:
            continue
        size = path.stat().st_size
        total += size
        if rel.startswith("processed/"):
            assert size < 1_000_000, f"{rel} is {size} bytes"
    assert total < 5_000_000, f"data/ total is {total} bytes"


def test_sampled_raw_file() -> None:
    """500-row sampled raw file committed (< 1 MB) when the fetch was live."""
    record = _load_record()
    sample = ROOT / "data" / "raw" / "crashes_sample.json"
    if record["synthetic"]:
        pytest.skip("synthetic fallback: no live sample file is produced")
    assert sample.exists()
    assert sample.stat().st_size < 1_000_000
    rows = json.loads(sample.read_text())
    assert len(rows) == 500


def _db_content(db_path: Path) -> dict:
    """Canonical DB content: schema + row multiset per table (not bytes)."""
    content: dict[str, dict] = {}
    with sqlite3.connect(db_path) as conn:
        tables = [
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
            )
        ]
        for table in tables:
            schema = conn.execute(f"PRAGMA table_info({table})").fetchall()
            columns = [(row[1], row[2], row[3], row[5]) for row in schema]
            rows = conn.execute(f"SELECT * FROM {table}").fetchall()
            content[table] = {"columns": columns, "rows": sorted(map(repr, rows))}
    return content


def _assert_same_content(first: dict, second: dict) -> None:
    assert set(first) == set(second)
    for table in first:
        assert first[table]["columns"] == second[table]["columns"], table
        assert len(first[table]["rows"]) == len(second[table]["rows"]), table
        assert first[table]["rows"] == second[table]["rows"], table


def _stamp_version(db_bytes: bytes, version: int) -> bytes:
    stamped = bytearray(db_bytes)
    stamped[96:100] = struct.pack(">I", version)
    return bytes(stamped)


def test_offline_rebuild_reproduces_processed_files() -> None:
    """--offline rebuild: deterministic CSVs byte-identical, DB content-identical.

    Float-carrying CSVs (hotspot z-scores) are compared within tolerance,
    never byte-exact (Day 26 lesson). data_source.json is not clobbered.
    """
    record_before = (ROOT / "data" / "data_source.json").read_bytes()
    before_csvs = {name: (PROCESSED / name).read_bytes() for name in DETERMINISTIC_CSVS}
    before_hotspot = pd.read_csv(PROCESSED / "hotspot_cells.csv")
    before_db = _db_content(DB)
    result = subprocess.run(
        [sys.executable, "-m", "src.data_pipeline", "--offline"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    for name, blob in before_csvs.items():
        assert (PROCESSED / name).read_bytes() == blob, name
    after_hotspot = pd.read_csv(PROCESSED / "hotspot_cells.csv")
    assert len(after_hotspot) == len(before_hotspot)
    merged = before_hotspot.merge(
        after_hotspot, on=["cell_lat", "cell_lon"], suffixes=("_before", "_after")
    )
    assert len(merged) == len(before_hotspot)
    assert (merged["crashes_before"] == merged["crashes_after"]).all()
    assert (merged["is_hotspot_before"] == merged["is_hotspot_after"]).all()
    assert (merged["zscore_before"] - merged["zscore_after"]).abs().max() <= 0.001
    # Per-cell severity is INTEGER: compared exactly, never by tolerance (§11.2).
    assert (merged["persons_injured_before"] == merged["persons_injured_after"]).all()
    assert (merged["persons_killed_before"] == merged["persons_killed_after"]).all()
    # Empty top_street reads back as NaN; compare with NaN normalised.
    assert (
        merged["top_street_before"].fillna("") == merged["top_street_after"].fillna("")
    ).all()
    _assert_same_content(before_db, _db_content(DB))
    assert (ROOT / "data" / "data_source.json").read_bytes() == record_before


def test_sqlite_version_stamp_does_not_change_content() -> None:
    """Stamping a DIFFERENT SQLite version still compares equal (Day 26).

    The committed file's own version is read first and a different one
    is stamped, so the test cannot pass vacuously.
    """
    committed = DB.read_bytes()
    own_version = struct.unpack(">I", committed[96:100])[0]
    other_version = 3046001 if own_version != 3046001 else 3045001
    stamped = _stamp_version(committed, other_version)
    assert struct.unpack(">I", stamped[96:100])[0] == other_version
    tmp = Path("/tmp/day29_stamp_test.sqlite")
    tmp.write_bytes(stamped)
    try:
        _assert_same_content(_db_content(DB), _db_content(tmp))
    finally:
        tmp.unlink(missing_ok=True)


def test_sqlite_content_comparison_rejects_genuine_change() -> None:
    """A changed value or a dropped row must fail the content comparison."""
    tmp = Path("/tmp/day29_change_test.sqlite")
    tmp.write_bytes(DB.read_bytes())
    try:
        with sqlite3.connect(tmp) as conn:
            conn.execute(
                "UPDATE borough_counts SET crashes = crashes + 1 WHERE borough = 'Manhattan'"
            )
            conn.commit()
        with pytest.raises(AssertionError):
            _assert_same_content(_db_content(DB), _db_content(tmp))
        tmp.write_bytes(DB.read_bytes())
        with sqlite3.connect(tmp) as conn:
            conn.execute(
                "DELETE FROM monthly_counts WHERE month = (SELECT MIN(month) FROM monthly_counts)"
            )
            conn.commit()
        with pytest.raises(AssertionError):
            _assert_same_content(_db_content(DB), _db_content(tmp))
    finally:
        tmp.unlink(missing_ok=True)


# --- Direct unit tests for src/data_pipeline (coverage) ---

import itertools
from unittest.mock import MagicMock, patch

import requests

from src import data_pipeline


def test_clean_crashes_toy(toy_crashes: pd.DataFrame) -> None:
    """Cleaning on the toy frame: title-case boroughs, kept rows reconcile."""
    cleaned, counts = data_pipeline.clean_crashes(
        toy_crashes, "2026-01-01", "2026-01-31"
    )
    assert counts["rows_fetched"] == 12
    assert counts["rows_kept"] == 12
    assert counts["dropped_duplicate_collision_id"] == 0
    assert set(cleaned["borough"]) == {"Manhattan", "Brooklyn"}
    assert cleaned["hour_of_day"].between(0, 23).all()
    assert cleaned["dow"].tolist() == [0] * 12  # 2026-01-05 is a Monday


def test_clean_crashes_zero_coordinates_count_as_missing(
    toy_crashes: pd.DataFrame,
) -> None:
    """A (0, 0) placeholder coordinate counts as missing (rule C2)."""
    frame = toy_crashes.copy()
    frame.loc[0, "latitude"] = 0.0
    frame.loc[0, "longitude"] = 0.0
    frame.loc[1, "latitude"] = None
    _, counts = data_pipeline.clean_crashes(frame, "2026-01-01", "2026-01-31")
    assert counts["rows_zero_coordinates"] == 1
    assert counts["rows_missing_coordinates"] == 2


def test_clean_crashes_drops_duplicates_and_out_of_window(
    toy_crashes: pd.DataFrame,
) -> None:
    """Duplicate collision_id and out-of-window rows are dropped + counted."""
    frame = pd.concat([toy_crashes, toy_crashes.iloc[[0]]], ignore_index=True)
    frame.loc[5, "crash_date"] = "2025-12-15T00:00:00.000"
    _, counts = data_pipeline.clean_crashes(frame, "2026-01-01", "2026-01-31")
    assert counts["rows_fetched"] == 13
    assert counts["dropped_duplicate_collision_id"] == 1
    assert counts["dropped_outside_window"] == 1
    assert counts["rows_kept"] == 11


def test_build_aggregates_toy_shapes(toy_crashes: pd.DataFrame) -> None:
    """Aggregates on the toy frame have the frozen shapes."""
    cleaned, _ = data_pipeline.clean_crashes(toy_crashes, "2026-01-01", "2026-01-31")
    aggregates = data_pipeline.build_aggregates(cleaned)
    assert len(aggregates["monthly_counts"]) == 1
    assert len(aggregates["hourly_counts"]) == 48
    assert len(aggregates["dow_counts"]) == 7
    assert len(aggregates["borough_counts"]) == 6
    assert len(aggregates["top_streets"]) == 2
    assert len(aggregates["factors"]) == 1
    assert len(aggregates["vehicles"]) == 1
    assert len(aggregates["severity_summary"]) == 4
    assert int(aggregates["monthly_counts"]["crashes"].sum()) == 12
    assert list(aggregates["monthly_counts"].columns) == [
        "month",
        "crashes",
        "persons_injured",
        "persons_killed",
    ]


def test_generate_synthetic_deterministic() -> None:
    """Synthetic fallback is deterministic (seed 42) with the live schema."""
    first = data_pipeline.generate_synthetic("2025-12-03", "2026-12-02")
    second = data_pipeline.generate_synthetic("2025-12-03", "2026-12-02")
    assert len(first) == 5000
    assert list(first.columns) == data_pipeline.FETCH_COLUMNS
    assert first["collision_id"].is_unique
    pd.testing.assert_frame_equal(first, second)


def test_fetch_page_retries_then_succeeds() -> None:
    """fetch_page retries a 503 twice, then returns the 200 payload."""
    bad = MagicMock()
    bad.status_code = 503
    good = MagicMock()
    good.status_code = 200
    good.json.return_value = [{"collision_id": "abc"}]
    with patch.object(requests, "get", side_effect=[bad, bad, good]) as mock_get:
        payload, retries = data_pipeline.fetch_page("https://example.invalid/x", {})
    assert payload == [{"collision_id": "abc"}]
    assert retries == 2
    assert mock_get.call_count == 3


def test_fetch_page_raises_after_three_attempts() -> None:
    """fetch_page raises after 3 failed attempts."""
    bad = MagicMock()
    bad.status_code = 503
    with (
        patch.object(requests, "get", return_value=bad),
        pytest.raises(requests.HTTPError),
    ):
        data_pipeline.fetch_page("https://example.invalid/x", {})


def test_chunk_bounds_cover_window_exactly() -> None:
    """The 12-month window splits into 183 two-day chunks, no gaps."""
    bounds = data_pipeline._chunk_bounds("2025-12-03", "2026-12-02")
    assert len(bounds) == 183
    assert bounds[0] == ("2025-12-03", "2025-12-04")
    assert bounds[-1] == ("2026-12-02", "2026-12-02")
    for (start_a, end_a), (start_b, _end_b) in itertools.pairwise(bounds):
        assert pd.Timestamp(start_b) == pd.Timestamp(end_a) + pd.Timedelta(days=1)


def test_window_where_format() -> None:
    """The $where clause matches the brief's exact query."""
    where = data_pipeline._window_where("2025-12-03", "2026-12-02")
    assert where == (
        "crash_date between '2025-12-03T00:00:00.000' " "and '2026-12-02T23:59:59.999'"
    )
