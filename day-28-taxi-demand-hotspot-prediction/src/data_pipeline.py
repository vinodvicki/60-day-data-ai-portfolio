"""Day 28 — Taxi Demand Hotspot Prediction: data pipeline.

Live fetch (one sequential streaming download per file, 3 attempts
with exponential backoff, ``PAR1`` magic verification, HTTP status
recorded), column-filtered Parquet read (five columns — requires
``pyarrow``), cleaning rules (plan §3.1), hour flooring and counting
to ``zone_hour``, zone GeoJSON via :mod:`src.geo`, hotspot/forecast
CSVs via :mod:`src.hotspot` / :mod:`src.forecast`, and the SQLite DB
with the 5 canonical SQL queries verified against the CSV summaries.

Modes (CLI ``--live | --offline | --use-cache``):

* ``--live`` — fetch all three files and rebuild everything; writes
  ``data_source.json`` with the fresh fetch record.
* ``--use-cache`` — no network: re-aggregate from the downloaded raw
  Parquet if present, else rebuild downstream from the committed
  processed aggregates. Does not overwrite an existing live
  ``data_source.json``.
* ``--offline`` — no network: rebuild everything downstream of the
  committed processed files. Never rewrites ``data_source.json``.

Size note (plan §4 vs real data, recorded honestly): September 2026
has 100,653 non-zero zone-hours, so ``zone_hour.csv`` is ~4.7 MB and
the SQLite DB ~7.5 MB even with ``zscore`` rounded to 3 decimals —
the 1 MB per-file rule cannot be met without dropping rows, which
the plan forbids ("do not drop rows to fit"). The pipeline therefore
records the oversize in ``data_source.json`` and prints a warning
instead of failing or dropping data; the deviation is documented in
``data/README.md``.
"""

from __future__ import annotations

import argparse
import json
import sqlite3
import time
from pathlib import Path

import numpy as np
import pandas as pd
import requests

try:
    from src import forecast as forecast_mod
    from src import geo as geo_mod
    from src import hotspot as hotspot_mod
    from src import sql_queries
except ImportError:  # pragma: no cover - direct src/ execution fallback
    import forecast as forecast_mod  # type: ignore[no-redef]
    import geo as geo_mod  # type: ignore[no-redef]
    import hotspot as hotspot_mod  # type: ignore[no-redef]
    import sql_queries  # type: ignore[no-redef]

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
RAW = DATA / "raw"
PROCESSED = DATA / "processed"

PARQUET_URL = (
    "https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2026-09.parquet"
)
LOOKUP_URL = "https://d37ci6vzurychx.cloudfront.net/misc/taxi_zone_lookup.csv"
SHAPEFILE_URL = "https://d37ci6vzurychx.cloudfront.net/misc/taxi_zones.zip"
FALLBACK_URL = (
    "https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2026-08.parquet"
)
PUBLISHER_PAGE = "https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page"
ACCESS_DATE = "2026-12-05"

PARQUET_NAME = "yellow_tripdata_2026-09.parquet"
LOOKUP_NAME = "taxi_zone_lookup.csv"
SHAPEFILE_NAME = "taxi_zones.zip"
SYNTHETIC_NAME = "yellow_tripdata_2026-09_synthetic.csv"

EXPECTED_COLUMNS = [
    "VendorID",
    "tpep_pickup_datetime",
    "tpep_dropoff_datetime",
    "passenger_count",
    "trip_distance",
    "RatecodeID",
    "store_and_fwd_flag",
    "PULocationID",
    "DOLocationID",
    "payment_type",
    "fare_amount",
    "extra",
    "mta_tax",
    "tip_amount",
    "tolls_amount",
    "improvement_surcharge",
    "total_amount",
    "congestion_surcharge",
    "airport_fee",
    "cbd_congestion_fee",
]
USE_COLUMNS = [
    "tpep_pickup_datetime",
    "PULocationID",
    "passenger_count",
    "trip_distance",
    "fare_amount",
]

SEP_START = pd.Timestamp("2026-09-01")
SEP_END = pd.Timestamp("2026-10-01")
LABOR_DAY = pd.Timestamp("2026-09-07").date()
NY_TZ = "America/New_York"

# GeoJSON simplification tolerance (degrees lon/lat) tuned until the
# serialised GeoJSON is under 1 MB; 0.0005 gives ~187 KB.
GEO_TOLERANCE = 0.0005
SIZE_LIMIT_BYTES = 1_000_000


def fetch_file(url: str, dest: Path, attempts: int = 3) -> dict:
    """Download ``url`` to ``dest`` (streaming, up to 3 attempts).

    Returns a record dict with url, status, bytes, seconds and
    last-modified. Raises on the final failed attempt.
    """
    last_error: Exception | None = None
    for attempt in range(1, attempts + 1):
        started = time.time()
        try:
            with requests.get(url, stream=True, timeout=120) as response:
                status = int(response.status_code)
                response.raise_for_status()
                dest.parent.mkdir(parents=True, exist_ok=True)
                with open(dest, "wb") as fh:
                    fh.writelines(response.iter_content(1 << 20))
                return {
                    "url": url,
                    "dest": str(dest.name),
                    "status": status,
                    "bytes": int(dest.stat().st_size),
                    "seconds": round(time.time() - started, 1),
                    "last_modified": response.headers.get("Last-Modified", ""),
                    "attempts": attempt,
                }
        except Exception as exc:  # noqa: BLE001 - retried, then raised
            last_error = exc
            if attempt < attempts:
                time.sleep(2**attempt)
    raise RuntimeError(f"fetch failed after {attempts} attempts: {url}") from last_error


def load_trips(parquet_path: Path) -> pd.DataFrame:
    """Load the five needed columns from the Parquet file.

    Verifies the ``PAR1`` magic bytes at both ends (a validation
    failure here is a synthetic-fallback trigger). Asserts the five
    needed columns exist and fails loudly otherwise. The 2025-03-18
    data dictionary lists 20 columns, but the shipped September 2026
    file has 19 — ``airport_fee`` is absent — so the full-20
    assertion in the plan does not hold for the real file; the actual
    column list is returned in ``df.attrs["all_columns"]`` and
    recorded in ``data_source.json`` instead of failing the build.
    """
    raw = parquet_path.read_bytes()
    if not (raw[:4] == b"PAR1" and raw[-4:] == b"PAR1"):
        raise ValueError(f"{parquet_path} is not a valid Parquet file (PAR1 magic)")
    import pyarrow.parquet as pq

    schema_names = pq.ParquetFile(parquet_path).schema_arrow.names
    missing = [c for c in USE_COLUMNS if c not in schema_names]
    if missing:
        raise ValueError(f"needed columns missing from Parquet file: {missing}")
    frame = pd.read_parquet(parquet_path, columns=USE_COLUMNS)
    frame.attrs["all_columns"] = schema_names
    frame.attrs["dictionary_missing"] = [
        c for c in EXPECTED_COLUMNS if c not in schema_names
    ]
    return frame


def build_zone_hour(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Clean trips and count to the zone-hour aggregate.

    Cleaning order (each count is on the rows surviving the previous
    step): null pickup datetime / null PULocationID, outside-September
    spillover, zones 264/265. Returns the sparse zone-hour frame
    (pickups > 0 only; a missing row means zero) with columns
    ``location_id, hour, pickups, dow, hour_of_day, is_weekend,
    is_holiday, zscore`` and the dropped-row counts.
    """
    counts: dict[str, int] = {"rows_loaded": len(df)}
    frame = df.copy()
    null_mask = frame["tpep_pickup_datetime"].isna() | frame["PULocationID"].isna()
    counts["dropped_null_datetime_or_location"] = int(null_mask.sum())
    frame = frame[~null_mask]
    in_sep = (frame["tpep_pickup_datetime"] >= SEP_START) & (
        frame["tpep_pickup_datetime"] < SEP_END
    )
    counts["dropped_outside_september"] = int((~in_sep).sum())
    frame = frame[in_sep]
    ranked_mask = frame["PULocationID"].between(1, 263)
    counts["dropped_zones_264_265"] = int((~ranked_mask).sum())
    frame = frame[ranked_mask]
    counts["rows_kept"] = len(frame)

    frame = frame.assign(hour=frame["tpep_pickup_datetime"].dt.floor("h"))
    grouped = (
        frame.groupby(["PULocationID", "hour"])
        .size()
        .reset_index(name="pickups")
        .rename(columns={"PULocationID": "location_id"})
    )
    # Full 263 x 720 grid (zeros included) for the z-score statistics.
    hours = pd.date_range(SEP_START, SEP_END, freq="h", inclusive="left")
    index = pd.MultiIndex.from_product(
        [range(1, 264), hours], names=["location_id", "hour"]
    )
    full = (
        grouped.set_index(["location_id", "hour"])["pickups"]
        .reindex(index, fill_value=0)
        .reset_index()
    )
    full["zscore"] = hotspot_mod.zscore(
        full.set_index(["location_id", "hour"])["pickups"]
    ).to_numpy()
    sparse = full[full["pickups"] > 0].copy()
    sparse["dow"] = sparse["hour"].dt.day_of_week
    sparse["hour_of_day"] = sparse["hour"].dt.hour
    sparse["is_weekend"] = (sparse["dow"] >= 5).astype(int)
    sparse["is_holiday"] = (sparse["hour"].dt.date == LABOR_DAY).astype(int)
    sparse["zscore"] = sparse["zscore"].round(3)
    sparse = (
        sparse[
            [
                "location_id",
                "hour",
                "pickups",
                "dow",
                "hour_of_day",
                "is_weekend",
                "is_holiday",
                "zscore",
            ]
        ]
        .sort_values(["location_id", "hour"], kind="stable")
        .reset_index(drop=True)
    )
    counts["zone_hour_rows"] = len(sparse)
    return sparse, counts


def format_hour_iso(hour: pd.Timestamp) -> str:
    """Naive TLC-local timestamp -> ISO text with the -04:00 offset."""
    return str(hour.tz_localize(NY_TZ).isoformat())


def build_full_grid(zone_hour: pd.DataFrame) -> pd.DataFrame:
    """Expand a sparse zone-hour frame to the full 263 x 720 grid.

    The input may carry ``hour`` as ISO text (committed CSV) or as
    ``Timestamp``; the output uses naive Timestamps and carries
    ``borough``/``zone`` when the input has them.
    """
    frame = zone_hour.copy()
    parsed_hours = pd.to_datetime(frame["hour"])
    if parsed_hours.dt.tz is not None:
        # Committed CSV hours carry the -04:00 offset; strip it back to
        # naive TLC-local time so the grid join matches.
        parsed_hours = parsed_hours.dt.tz_localize(None)
    frame["hour"] = parsed_hours
    hours = pd.date_range(SEP_START, SEP_END, freq="h", inclusive="left")
    index = pd.MultiIndex.from_product(
        [range(1, 264), hours], names=["location_id", "hour"]
    )
    grid = (
        frame.set_index(["location_id", "hour"])["pickups"]
        .reindex(index, fill_value=0)
        .reset_index()
    )
    grid["zscore"] = hotspot_mod.zscore(
        grid.set_index(["location_id", "hour"])["pickups"]
    ).to_numpy()
    grid["dow"] = grid["hour"].dt.day_of_week
    grid["hour_of_day"] = grid["hour"].dt.hour
    grid["is_weekend"] = (grid["dow"] >= 5).astype(int)
    grid["is_holiday"] = (grid["hour"].dt.date == LABOR_DAY).astype(int)
    grid["zscore"] = grid["zscore"].round(3)
    extra = [c for c in ("borough", "zone") if c in frame.columns]
    if extra:
        meta = frame.drop_duplicates("location_id")[["location_id"] + extra]
        grid = grid.merge(meta, on="location_id", how="left")
    return grid


def build_zones(lookup_path: Path) -> pd.DataFrame:
    """Zones table from the lookup CSV (265 rows, verbatim names)."""
    zones = pd.read_csv(lookup_path)
    zones.columns = ["location_id", "borough", "zone", "service_zone"]
    zones["location_id"] = zones["location_id"].astype(int)
    zones["ranked"] = zones["location_id"].between(1, 263).astype(int)
    zones = zones.sort_values("location_id", kind="stable").reset_index(drop=True)
    return zones[["location_id", "borough", "zone", "service_zone", "ranked"]]


def build_geojson_data(zones: pd.DataFrame) -> tuple[dict, str, float, int]:
    """Build the simplified zone GeoJSON from the shapefile ZIP.

    Returns ``(geojson, crs, tolerance, size_bytes)``. The tolerance
    starts at 0.0005 and is raised until the serialised GeoJSON is
    under 1 MB (it is ~187 KB at 0.0005, so no raise is expected).
    """
    polygons, crs = geo_mod.read_zones_shapefile(RAW / SHAPEFILE_NAME)
    wgs84 = [
        {
            "location_id": p["location_id"],
            "borough": p["borough"],
            "zone": p["zone"],
            "parts": [geo_mod.to_wgs84(part, crs) for part in p["parts"]],
        }
        for p in polygons
    ]
    tolerance = GEO_TOLERANCE
    while True:
        simplified = geo_mod.simplify_geometry(wgs84, tolerance)
        geojson = geo_mod.build_geojson(simplified, zones)
        size = len(json.dumps(geojson, separators=(",", ":")).encode("utf-8"))
        if size < SIZE_LIMIT_BYTES or tolerance >= 0.01:
            break
        tolerance *= 2
    return geojson, crs, tolerance, size


def build_sqlite(
    zone_hour: pd.DataFrame,
    zones: pd.DataFrame,
    forecasts: pd.DataFrame,
    metrics: pd.DataFrame,
    db_path: Path,
) -> None:
    """Write the four-table SQLite DB (counts INTEGER, rates REAL).

    ``forecasts`` is one row per (zone, hour) with both predictions
    present; the ``method`` column is ``"both"`` for every row because
    the row carries both methods' predictions (recorded in
    ``data/README.md``).
    """
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()
    zone_hour_db = zone_hour.copy()
    zone_hour_db["hour"] = zone_hour_db["hour"].apply(
        lambda h: format_hour_iso(h) if isinstance(h, pd.Timestamp) else str(h)
    )
    forecasts_db = forecasts.copy()
    forecasts_db["hour"] = forecasts_db["hour"].apply(
        lambda h: format_hour_iso(h) if isinstance(h, pd.Timestamp) else str(h)
    )
    forecasts_db = forecasts_db.assign(method="both")
    metrics_db = metrics.drop(columns=["mean_hourly_pickups"])
    with sqlite3.connect(db_path) as conn:
        zones.to_sql(
            "zones",
            conn,
            index=False,
            dtype={
                "location_id": "INTEGER",
                "borough": "TEXT",
                "zone": "TEXT",
                "service_zone": "TEXT",
                "ranked": "INTEGER",
            },
        )
        zone_hour_db.to_sql(
            "zone_hour",
            conn,
            index=False,
            dtype={
                "location_id": "INTEGER",
                "hour": "TEXT",
                "pickups": "INTEGER",
                "dow": "INTEGER",
                "hour_of_day": "INTEGER",
                "is_weekend": "INTEGER",
                "is_holiday": "INTEGER",
                "zscore": "REAL",
            },
        )
        forecasts_db[
            [
                "location_id",
                "hour",
                "actual",
                "predicted_seasonal_naive",
                "predicted_profile",
                "method",
            ]
        ].to_sql(
            "forecasts",
            conn,
            index=False,
            dtype={
                "location_id": "TEXT",
                "hour": "TEXT",
                "actual": "INTEGER",
                "predicted_seasonal_naive": "REAL",
                "predicted_profile": "REAL",
                "method": "TEXT",
            },
        )
        metrics_db.to_sql(
            "metrics",
            conn,
            index=False,
            dtype={
                "location_id": "TEXT",
                "method": "TEXT",
                "mae": "REAL",
                "rmse": "REAL",
                "bias": "REAL",
                "n_test_hours": "INTEGER",
            },
        )


def write_zone_hour_csv(zone_hour: pd.DataFrame, path: Path) -> int:
    """Write ``zone_hour.csv`` (hour as ISO text); return size in bytes."""
    out = zone_hour.copy()
    out["hour"] = out["hour"].apply(
        lambda h: format_hour_iso(h) if isinstance(h, pd.Timestamp) else str(h)
    )
    out.to_csv(path, index=False)
    return int(path.stat().st_size)


def write_forecast_csvs(
    forecasts: pd.DataFrame, metrics: pd.DataFrame, summary: pd.DataFrame
) -> pd.DataFrame:
    """Write the top-20 + citywide ``forecasts.csv`` subset (3,528 rows)."""
    top20 = [str(z) for z in summary.head(20)["location_id"]]
    subset = forecasts[
        forecasts["location_id"].isin(top20 + [forecast_mod.CITYWIDE])
    ].copy()
    subset["hour"] = subset["hour"].apply(
        lambda h: format_hour_iso(h) if isinstance(h, pd.Timestamp) else str(h)
    )
    subset = subset[
        [
            "location_id",
            "hour",
            "actual",
            "predicted_seasonal_naive",
            "predicted_profile",
        ]
    ]
    # Numeric zone order, CITYWIDE last (string sort would mis-order
    # 2-digit zone ids such as 68 and 79).
    subset["series_rank"] = subset["location_id"].apply(
        lambda v: 9999 if v == forecast_mod.CITYWIDE else int(v)
    )
    subset = (
        subset.sort_values(["series_rank", "hour"], kind="stable")
        .drop(columns=["series_rank"])
        .reset_index(drop=True)
    )
    subset.to_csv(PROCESSED / "forecasts.csv", index=False)
    metrics.to_csv(PROCESSED / "metrics.csv", index=False)
    return subset


def build_downstream(zone_hour: pd.DataFrame, zones: pd.DataFrame) -> dict:
    """Rebuild hotspot/forecast outputs + SQLite from a zone-hour frame.

    Returns a dict of sizes/row counts for the fetch record. The input
    frame may use ISO-text hours (committed CSV) or Timestamps.
    """
    grid = build_full_grid(zone_hour)
    # hotspot_summary needs borough/zone names on the grid.
    grid = grid.merge(
        zones[["location_id", "borough", "zone"]], on="location_id", how="left"
    )
    summary = hotspot_mod.hotspot_summary(grid)
    summary.to_csv(PROCESSED / "hotspot_summary.csv", index=False)
    forecasts, metrics = forecast_mod.forecast_all(grid)
    write_forecast_csvs(forecasts, metrics, summary)
    build_sqlite(
        zone_hour, zones, forecasts, metrics, PROCESSED / "taxi_hotspots.sqlite"
    )
    return {
        "hotspot_summary_rows": len(summary),
        "forecasts_rows_all": len(forecasts),
        "forecasts_csv_rows": len(pd.read_csv(PROCESSED / "forecasts.csv")),
        "metrics_rows": len(metrics),
        "sqlite_bytes": int((PROCESSED / "taxi_hotspots.sqlite").stat().st_size),
    }


def build_synthetic(zones: pd.DataFrame) -> pd.DataFrame:
    """Labelled synthetic fallback (brief §4, seed 42) — live fetch failed.

    Lognormal zone base rates (a few large zones, long tail), an
    hour-of-week profile (weekday AM/PM peaks, Fri/Sat late night,
    Sunday-morning trough), Poisson counts. Returns a sparse zone-hour
    frame in the same schema as the live path. Never mixes with live
    rows; the synthetic CSV is git-ignored and ``data_source.json``
    records ``synthetic: true``.
    """
    rng = np.random.default_rng(42)
    hours = pd.date_range(SEP_START, SEP_END, freq="h", inclusive="left")
    big_zones = {237: 240.0, 236: 215.0, 132: 210.0, 161: 200.0, 186: 165.0, 230: 145.0}
    base: dict[int, float] = {}
    for location_id in range(1, 264):
        if location_id in big_zones:
            base[location_id] = big_zones[location_id]
        else:
            base[location_id] = float(rng.lognormal(mean=2.2, sigma=1.1))
    profile = np.ones((7, 24))
    for dow in range(5):
        profile[dow, 7:10] = 1.8
        profile[dow, 17:20] = 2.0
    profile[4, 22:24] = 1.7
    profile[5, 0:3] = 1.7
    profile[5, 22:24] = 1.7
    profile[6, 4:7] = 0.35
    profile[6, 0:3] = 0.6
    rows: list[dict] = []
    for location_id in range(1, 264):
        lam = base[location_id] * np.array(
            [profile[int(h.day_of_week), int(h.hour)] for h in hours]
        )
        counts = rng.poisson(lam)
        for hour, count in zip(hours, counts):
            if count > 0:
                rows.append(
                    {"location_id": location_id, "hour": hour, "pickups": int(count)}
                )
    frame = pd.DataFrame(rows)
    synthetic_path = RAW / SYNTHETIC_NAME
    frame.to_csv(synthetic_path, index=False)
    grid = build_full_grid(
        frame.assign(
            dow=frame["hour"].dt.day_of_week,
            hour_of_day=frame["hour"].dt.hour,
            is_weekend=(frame["hour"].dt.day_of_week >= 5).astype(int),
            is_holiday=(frame["hour"].dt.date == LABOR_DAY).astype(int),
            zscore=0.0,
        )
    )
    sparse = grid[grid["pickups"] > 0].copy()
    return sparse[
        [
            "location_id",
            "hour",
            "pickups",
            "dow",
            "hour_of_day",
            "is_weekend",
            "is_holiday",
            "zscore",
        ]
    ]


def write_data_source(record: dict) -> None:
    """Write ``data/data_source.json``."""
    (DATA / "data_source.json").write_text(json.dumps(record, indent=2) + "\n")


def base_source_record() -> dict:
    """Static provenance fields shared by every run."""
    return {
        "source": "NYC Taxi & Limousine Commission, TLC Trip Record Data",
        "publisher_page": PUBLISHER_PAGE,
        "access_date": ACCESS_DATE,
        "window": "2026-09-01 to 2026-09-30 (September 2026, yellow taxi only)",
        "files": {
            "trips_parquet": {
                "url": PARQUET_URL,
                "size_bytes": 67374896,
                "last_modified": "2026-10-29 13:56 UTC",
            },
            "zone_lookup_csv": {
                "url": LOOKUP_URL,
                "size_bytes": 12331,
                "last_modified": "2024-02-22",
            },
            "zone_shapefile_zip": {
                "url": SHAPEFILE_URL,
                "size_bytes": 1022574,
                "last_modified": "2026-02-19",
            },
        },
        "fallback_month_url": FALLBACK_URL,
        "october_2026_note": "yellow_tripdata_2026-10.parquet returns HTTP 403 "
        "(not yet published as of 2026-12-05); September 2026 is frozen, "
        "do not switch months mid-build.",
        "attribution": "Source: NYC Taxi & Limousine Commission, TLC Trip "
        "Record Data — September 2026 yellow taxi trips, "
        f"{PUBLISHER_PAGE}. Accessed 2026-12-05.",
        "disclaimer": "The trip data was collected and provided by TPEP "
        "technology providers, not created by TLC, and TLC makes no "
        "representation as to its accuracy.",
    }


def run_live() -> dict:
    """--live: fetch, aggregate, build everything, write the record.

    Only a fetch failure (after retries) or a Parquet validation
    failure triggers the synthetic fallback. Any other error (e.g. a
    needed column missing) fails loudly instead of silently
    substituting synthetic data.
    """
    PROCESSED.mkdir(parents=True, exist_ok=True)
    RAW.mkdir(parents=True, exist_ok=True)
    record = base_source_record()
    record["synthetic"] = False
    synthetic = False
    try:
        fetch_records = {
            "trips_parquet": fetch_file(PARQUET_URL, RAW / PARQUET_NAME),
            "zone_lookup_csv": fetch_file(LOOKUP_URL, RAW / LOOKUP_NAME),
            "zone_shapefile_zip": fetch_file(SHAPEFILE_URL, RAW / SHAPEFILE_NAME),
        }
        record["fetch"] = fetch_records
    except RuntimeError:
        synthetic = True
        record["fetch_failed"] = True
    if not synthetic:
        try:
            trips = load_trips(RAW / PARQUET_NAME)
        except ValueError as exc:
            if "not a valid Parquet file" in str(exc):
                synthetic = True
                record["fetch_failed"] = True
                record["fetch_failure_reason"] = str(exc)
            else:
                raise
    if synthetic:
        # Synthetic fallback (brief section 4): only on fetch/validation failure.
        zones = build_zones(RAW / LOOKUP_NAME)
        record["synthetic"] = True
        record["seed"] = 42
        zone_hour = build_synthetic(zones)
        counts = {
            "rows_loaded": 0,
            "dropped_null_datetime_or_location": 0,
            "dropped_outside_september": 0,
            "dropped_zones_264_265": 0,
            "rows_kept": int(zone_hour["pickups"].sum()),
            "zone_hour_rows": len(zone_hour),
        }
    else:
        record["dtypes"] = {c: str(t) for c, t in trips.dtypes.items()}
        record["parquet_columns"] = list(trips.attrs.get("all_columns", []))
        record["dictionary_columns_absent_from_file"] = list(
            trips.attrs.get("dictionary_missing", [])
        )
        zone_hour, counts = build_zone_hour(trips)
    record["cleaning_counts"] = counts
    zones = build_zones(RAW / LOOKUP_NAME)
    zones.to_csv(PROCESSED / "zones.csv", index=False)
    zone_hour_size = write_zone_hour_csv(zone_hour, PROCESSED / "zone_hour.csv")
    record["zone_hour_csv_bytes"] = zone_hour_size
    if zone_hour_size > SIZE_LIMIT_BYTES:
        record["size_note"] = (
            f"zone_hour.csv is {zone_hour_size} bytes (> 1 MB) with zscore "
            f"rounded to 3 decimals; {counts['zone_hour_rows']:,} non-zero "
            "zone-hours cannot fit under 1 MB without dropping rows, which "
            "the plan forbids. Recorded here and in data/README.md; not dropped."
        )
        print(f"WARNING: zone_hour.csv is {zone_hour_size} bytes (> 1 MB)")
    # Geometry is independent of the trip data: build it whenever the
    # shapefile ZIP is present, even on the synthetic fallback.
    if (RAW / SHAPEFILE_NAME).exists():
        geojson, crs, tolerance, geo_size = build_geojson_data(zones)
        (PROCESSED / "zone_geo.json").write_text(
            json.dumps(geojson, separators=(",", ":"))
        )
        record["crs"] = crs
        record["simplification_tolerance"] = tolerance
        record["zone_geo_json_bytes"] = geo_size
    else:
        geojson = {"type": "FeatureCollection", "features": []}
        record["crs"] = "shapefile ZIP unavailable - no geometry built"
        record["simplification_tolerance"] = None
        record["zone_geo_json_bytes"] = 0
        (PROCESSED / "zone_geo.json").write_text(json.dumps(geojson))
    # Busiest zone-hour of the month.
    busiest = zone_hour.loc[zone_hour["pickups"].idxmax()]
    record["busiest_zone_hour"] = {
        "location_id": int(busiest["location_id"]),
        "hour": format_hour_iso(busiest["hour"]),
        "pickups": int(busiest["pickups"]),
    }
    downstream = build_downstream(zone_hour, zones)
    record.update(downstream)
    if downstream["sqlite_bytes"] > SIZE_LIMIT_BYTES:
        record["sqlite_size_note"] = (
            f"taxi_hotspots.sqlite is {downstream['sqlite_bytes']} bytes "
            "(> 1 MB); the zone_hour table alone holds "
            f"{counts['zone_hour_rows']:,} rows and cannot fit under 1 MB "
            "in the specified schema. Recorded here and in data/README.md; "
            "no rows dropped."
        )
        print(f"WARNING: taxi_hotspots.sqlite is {downstream['sqlite_bytes']} bytes")
    write_data_source(record)
    # Verify the canonical SQL queries against the CSV summaries.
    results = sql_queries.run_queries(PROCESSED / "taxi_hotspots.sqlite")
    top_sql = results["top_zones"]
    summary = pd.read_csv(PROCESSED / "hotspot_summary.csv")
    assert top_sql["location_id"].tolist() == summary.head(10)["location_id"].tolist()
    assert (
        top_sql["total_pickups"].tolist() == summary.head(10)["total_pickups"].tolist()
    )
    print("pipeline OK: SQL top-10 matches hotspot_summary.csv")
    return record


def run_offline() -> None:
    """--offline: rebuild downstream files from committed aggregates.

    No network, no ``data_source.json`` rewrite.
    """
    zone_hour = pd.read_csv(PROCESSED / "zone_hour.csv")
    zones = pd.read_csv(PROCESSED / "zones.csv")
    build_downstream(zone_hour, zones)
    print("offline rebuild OK")


def run_use_cache() -> None:
    """--use-cache: no network; parquet if present, else processed files."""
    if (RAW / PARQUET_NAME).exists():
        trips = load_trips(RAW / PARQUET_NAME)
        zone_hour, counts = build_zone_hour(trips)
        zones = build_zones(RAW / LOOKUP_NAME)
        zones.to_csv(PROCESSED / "zones.csv", index=False)
        write_zone_hour_csv(zone_hour, PROCESSED / "zone_hour.csv")
        if not (PROCESSED / "zone_geo.json").exists():
            geojson, _crs, _tol, _size = build_geojson_data(zones)
            (PROCESSED / "zone_geo.json").write_text(
                json.dumps(geojson, separators=(",", ":"))
            )
        build_downstream(zone_hour, zones)
        print(f"use-cache OK (re-aggregated from parquet; kept={counts['rows_kept']})")
    else:
        run_offline()


def main() -> None:
    """CLI entry point: ``--live | --offline | --use-cache``."""
    parser = argparse.ArgumentParser(description="Day 28 taxi hotspot pipeline")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--live", action="store_true", help="fetch + rebuild all")
    group.add_argument(
        "--offline", action="store_true", help="rebuild from processed files"
    )
    group.add_argument(
        "--use-cache", action="store_true", help="rebuild without network"
    )
    args = parser.parse_args()
    if args.offline:
        run_offline()
    elif args.use_cache:
        run_use_cache()
    else:
        run_live()


if __name__ == "__main__":
    main()
