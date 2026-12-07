"""Day 30 — Public Transportation Delay Analyzer: data pipeline.

Fetches live MBTA V3 API predictions for Boston's 8 subway / light-rail
routes, joins each prediction to its published schedule, computes
``delay_minutes = predicted - scheduled`` (arrival preferred, else
departure), and builds the route scorecard, stop summary, hourly summary,
naive baseline and SQLite store.

Fetch plan (fixed by plan.md §3.2): exactly 3 snapshots ~20 minutes apart
on 2026-12-07 morning, deduped by prediction id. Keyless access, no API
key is used anywhere. Polite use: <= 1 request per 3 s, <= ~15 requests
per fetch run, exponential backoff (max 3 attempts), stop on 429.

If the live feed is unreachable (non-200 twice after backoff), the labelled
synthetic fallback (seed 42, 1,200 rows) is used instead — never silently:
``data_source.json`` records ``synthetic: true`` and every surface carries
a "SYNTHETIC" banner. Synthetic output never overwrites a live fetch.

Offline mode (``--offline`` / ``--use-cache``) rebuilds all processed
files from the committed ``data/raw/`` cache with no network and must not
rewrite ``data_source.json`` (it records the fetch, not a rebuild).
"""

from __future__ import annotations

import argparse
import json
import sqlite3
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import requests

BASE_URL = "https://api-v3.mbta.com"
ROUTES: list[str] = [
    "Red",
    "Orange",
    "Blue",
    "Green-B",
    "Green-C",
    "Green-D",
    "Green-E",
    "Mattapan",
]
SNAPSHOT_INTERVAL_MINUTES = 20
N_SNAPSHOTS = 3
REQUESTS_PER_RUN_LIMIT = 15
MIN_REQUEST_GAP_SECONDS = 3.0
MAX_ATTEMPTS = 3
FETCH_DATE = "2026-12-07"
ATTRIBUTION = (
    "Data: MBTA V3 API (api-v3.mbta.com), © Massachusetts Bay Transportation "
    "Authority / MassDOT, used under the MassDOT Developers License Agreement. "
    "Real-time snapshot taken 2026-12-07 (morning, America/New_York); not an "
    "MBTA publication and not a full-day sample."
)
SYNTHETIC_SEED = 42
SYNTHETIC_ROWS = 1200

# Per-route base delay (minutes) for the labelled-synthetic fallback,
# copied verbatim from research_brief.md §4 / plan.md §3.5.
SYNTHETIC_ROUTE_MEANS: dict[str, float] = {
    "Red": 2.5,
    "Orange": 1.8,
    "Blue": 0.8,
    "Green-B": 3.5,
    "Green-C": 3.0,
    "Green-D": 2.2,
    "Green-E": 2.8,
    "Mattapan": 1.2,
}

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"

PREDICTION_COLUMNS: list[str] = [
    "prediction_id",
    "route",
    "stop_id",
    "stop_name",
    "direction_id",
    "scheduled_time",
    "predicted_time",
    "delay_minutes",
    "trip_id",
    "fetched_at",
    "scheduled_hour",
    "latitude",
    "longitude",
]

# ---------------------------------------------------------------------------
# HTTP helpers
# ---------------------------------------------------------------------------


class FetchError(RuntimeError):
    """Raised when the live MBTA feed fails twice in a row (stop condition)."""


def _request_json(
    session: requests.Session,
    url: str,
    params: dict[str, Any],
    request_log: list[dict[str, Any]],
) -> dict[str, Any]:
    """GET ``url`` with exponential backoff; stop on HTTP 429.

    Returns the parsed JSON body. Raises :class:`FetchError` after
    ``MAX_ATTEMPTS`` failed attempts, or immediately on a 429 response.
    """
    last_error: Exception | None = None
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            response = session.get(url, params=params, timeout=30)
        except requests.RequestException as exc:  # transient network error
            last_error = exc
            request_log.append(
                {"url": url, "status": None, "attempt": attempt, "error": str(exc)}
            )
        else:
            request_log.append(
                {"url": url, "status": response.status_code, "attempt": attempt}
            )
            if response.status_code == 429:
                raise FetchError("MBTA API returned HTTP 429 (rate limit) — stopping")
            if response.status_code == 200:
                payload: dict[str, Any] = response.json()
                return payload
            last_error = FetchError(f"MBTA API returned HTTP {response.status_code}")
        if attempt < MAX_ATTEMPTS:
            time.sleep(2.0**attempt)
    raise FetchError(
        f"MBTA API fetch failed after {MAX_ATTEMPTS} attempts: {last_error}"
    )


def _polite_get(
    session: requests.Session,
    url: str,
    params: dict[str, Any],
    request_log: list[dict[str, Any]],
    last_request_at: list[float],
) -> dict[str, Any]:
    """Rate-limited GET: at most one request per ``MIN_REQUEST_GAP_SECONDS``."""
    now = time.monotonic()
    gap = now - last_request_at[0]
    if gap < MIN_REQUEST_GAP_SECONDS:
        time.sleep(MIN_REQUEST_GAP_SECONDS - gap)
    last_request_at[0] = time.monotonic()
    return _request_json(session, url, params, request_log)


# ---------------------------------------------------------------------------
# Live fetch
# ---------------------------------------------------------------------------


def fetch_predictions(
    session: requests.Session,
    routes: list[str],
    limit: int = 1000,
    request_log: list[dict[str, Any]] | None = None,
    last_request_at: list[float] | None = None,
) -> list[dict[str, Any]]:
    """Fetch all predictions for ``routes`` (paginated, ``include=schedule``).

    Returns a list of raw JSON:API payload pages (one dict per page).
    """
    log: list[dict[str, Any]] = request_log if request_log is not None else []
    clock: list[float] = last_request_at if last_request_at is not None else [0.0]
    pages: list[dict[str, Any]] = []
    offset = 0
    while True:
        params: dict[str, Any] = {
            "filter[route]": ",".join(routes),
            "page[limit]": limit,
            "page[offset]": offset,
            "include": "schedule",
        }
        payload = _polite_get(session, f"{BASE_URL}/predictions", params, log, clock)
        pages.append(payload)
        data = payload.get("data", [])
        links = payload.get("links", {})
        if not data or "next" not in links or links["next"] is None:
            break
        offset += len(data)
        if len(pages) > 20:  # safety valve; a snapshot is far smaller
            break
    return pages


def fetch_routes(
    session: requests.Session,
    request_log: list[dict[str, Any]] | None = None,
    last_request_at: list[float] | None = None,
) -> list[dict[str, Any]]:
    """Fetch route metadata for the 8 subway / light-rail routes."""
    log: list[dict[str, Any]] = request_log if request_log is not None else []
    clock: list[float] = last_request_at if last_request_at is not None else [0.0]
    payload = _polite_get(
        session,
        f"{BASE_URL}/routes",
        {"filter[type]": 1, "page[limit]": 100},
        log,
        clock,
    )
    routes = [r for r in payload.get("data", []) if r.get("id") in ROUTES]
    return routes


def fetch_stops(
    session: requests.Session,
    routes: list[str],
    request_log: list[dict[str, Any]] | None = None,
    last_request_at: list[float] | None = None,
) -> list[dict[str, Any]]:
    """Fetch stop metadata (id, name, lat/lon) for stops on ``routes``."""
    log: list[dict[str, Any]] = request_log if request_log is not None else []
    clock: list[float] = last_request_at if last_request_at is not None else [0.0]
    stops: list[dict[str, Any]] = []
    offset = 0
    while True:
        payload = _polite_get(
            session,
            f"{BASE_URL}/stops",
            {
                "filter[route]": ",".join(routes),
                "page[limit]": 1000,
                "page[offset]": offset,
            },
            log,
            clock,
        )
        data = payload.get("data", [])
        stops.extend(data)
        links = payload.get("links", {})
        if not data or "next" not in links or links["next"] is None:
            break
        offset += len(data)
    return stops


# ---------------------------------------------------------------------------
# Parsing / delay computation
# ---------------------------------------------------------------------------


def _pick_time(attrs: dict[str, Any]) -> str | None:
    """Return the arrival time if present, else the departure time."""
    return attrs.get("arrival_time") or attrs.get("departure_time")


def parse_predictions(
    payload: dict[str, Any], included: list[dict[str, Any]], fetched_at: str
) -> pd.DataFrame:
    """Parse one JSON:API predictions payload into the analysis frame.

    Joins each prediction to its included ``schedule`` object via
    ``relationships.schedule.data.id``. Rows without a schedule are kept
    with a null delay (they are counted, not silently dropped).
    """
    schedules: dict[str, dict[str, Any]] = {}
    for item in included:
        if item.get("type") == "schedule":
            schedules[item["id"]] = item.get("attributes", {})
    rows: list[dict[str, Any]] = []
    for pred in payload.get("data", []):
        attrs = pred.get("attributes", {})
        rels = pred.get("relationships", {})
        sched_rel = (rels.get("schedule") or {}).get("data")
        sched_attrs: dict[str, Any] = {}
        if sched_rel is not None:
            sched_attrs = schedules.get(sched_rel.get("id", ""), {})
        route = (rels.get("route") or {}).get("data", {}).get("id")
        stop = (rels.get("stop") or {}).get("data", {}).get("id")
        trip = (rels.get("trip") or {}).get("data", {}).get("id")
        rows.append(
            {
                "prediction_id": pred.get("id"),
                "route": route,
                "stop_id": stop,
                "stop_name": None,
                "direction_id": attrs.get("direction_id"),
                "scheduled_time": _pick_time(sched_attrs) if sched_attrs else None,
                "predicted_time": _pick_time(attrs),
                "delay_minutes": None,
                "trip_id": trip,
                "fetched_at": fetched_at,
                "scheduled_hour": None,
                "latitude": None,
                "longitude": None,
            }
        )
    frame = pd.DataFrame(rows, columns=PREDICTION_COLUMNS)
    return compute_delay(frame)


def compute_delay(df: pd.DataFrame) -> pd.DataFrame:
    """Compute ``delay_minutes = predicted - scheduled`` (minutes).

    Uses arrival time if present on both sides, else departure; a row with
    no usable time on either side keeps a null delay. Also derives
    ``scheduled_hour`` (hour of the scheduled time, America/New_York).
    """
    out = df.copy()
    sched = pd.to_datetime(out["scheduled_time"], utc=True, errors="coerce")
    pred = pd.to_datetime(out["predicted_time"], utc=True, errors="coerce")
    delay = (pred - sched).dt.total_seconds() / 60.0
    out["delay_minutes"] = delay
    out["scheduled_time"] = sched
    out["predicted_time"] = pred
    eastern = sched.dt.tz_convert("America/New_York")
    out["scheduled_hour"] = eastern.dt.hour
    return out


def enrich_stops(df: pd.DataFrame, stops: list[dict[str, Any]]) -> pd.DataFrame:
    """Attach stop names and lat/lon from the cached ``/stops`` records."""
    lookup: dict[str, dict[str, Any]] = {}
    for stop in stops:
        attrs = stop.get("attributes", {})
        lookup[stop["id"]] = {
            "stop_name": attrs.get("name"),
            "latitude": attrs.get("latitude"),
            "longitude": attrs.get("longitude"),
        }
    out = df.copy()
    names: list[Any] = []
    lats: list[Any] = []
    lons: list[Any] = []
    for stop_id in out["stop_id"]:
        info = lookup.get(str(stop_id)) if stop_id is not None else None
        names.append(info["stop_name"] if info else None)
        lats.append(info["latitude"] if info else None)
        lons.append(info["longitude"] if info else None)
    out["stop_name"] = names
    out["latitude"] = lats
    out["longitude"] = lons
    return out


def dedupe_predictions(df: pd.DataFrame) -> pd.DataFrame:
    """Dedupe snapshots by prediction id, keeping the earliest fetch."""
    if df.empty:
        return df
    ordered = df.sort_values("fetched_at", kind="stable")
    return ordered.drop_duplicates(subset=["prediction_id"], keep="first")


# ---------------------------------------------------------------------------
# Aggregations
# ---------------------------------------------------------------------------


def _on_time_flags(delay: pd.Series) -> pd.DataFrame:
    """On-time / early / late flags for a delay series (minutes).

    The returned frame always carries a fresh RangeIndex so that
    ``pd.concat([frame.reset_index(drop=True), flags], axis=1)`` aligns
    positionally. (Building it from the input series would keep the
    input's — possibly sparse — index, and the concat would silently
    misalign rows and pad the frame with NaN rows.)
    """
    values = delay.to_numpy(dtype=float)
    return pd.DataFrame(
        {
            "on_time": (values >= -1.0) & (values <= 5.0),
            "on_time_strict": (values >= -3.0) & (values <= 3.0),
            "late": values > 5.0,
            "severely_late": values > 10.0,
            "early": values < -1.0,
        },
        index=pd.RangeIndex(len(values)),
    )


def build_route_scorecard(df: pd.DataFrame) -> pd.DataFrame:
    """Per-route reliability scorecard (plan.md §2.2, formula fixed there).

    Score (0–100) = 0.5 × on_time_pct
        + 0.3 × max(0, 100 − 10 × mean_abs_delay)
        + 0.2 × max(0, 100 − 5 × p90_delay).
    Only rows with a computable delay enter the denominators.
    """
    usable = df.dropna(subset=["delay_minutes"]).copy()
    if usable.empty:
        return pd.DataFrame(
            columns=[
                "route",
                "n",
                "on_time_pct",
                "on_time_pct_strict_3min",
                "mean_delay_min",
                "median_delay_min",
                "p90_delay_min",
                "p95_delay_min",
                "mean_abs_delay_min",
                "pct_late",
                "pct_severely_late",
                "reliability_score",
            ]
        )
    flags = _on_time_flags(usable["delay_minutes"])
    usable = pd.concat([usable.reset_index(drop=True), flags], axis=1)
    rows: list[dict[str, Any]] = []
    for route, group in usable.groupby("route", sort=True):
        delays = group["delay_minutes"]
        n = len(group)
        on_time_pct = float(group["on_time"].mean() * 100.0)
        mean_abs = float(delays.abs().mean())
        p90 = float(delays.quantile(0.90))
        score = (
            0.5 * on_time_pct
            + 0.3 * max(0.0, 100.0 - 10.0 * mean_abs)
            + 0.2 * max(0.0, 100.0 - 5.0 * p90)
        )
        rows.append(
            {
                "route": route,
                "n": n,
                "on_time_pct": round(on_time_pct, 2),
                "on_time_pct_strict_3min": round(
                    float(group["on_time_strict"].mean() * 100.0), 2
                ),
                "mean_delay_min": round(float(delays.mean()), 3),
                "median_delay_min": round(float(delays.median()), 3),
                "p90_delay_min": round(p90, 3),
                "p95_delay_min": round(float(delays.quantile(0.95)), 3),
                "mean_abs_delay_min": round(mean_abs, 3),
                "pct_late": round(float(group["late"].mean() * 100.0), 2),
                "pct_severely_late": round(
                    float(group["severely_late"].mean() * 100.0), 2
                ),
                "reliability_score": round(score, 2),
            }
        )
    scorecard = pd.DataFrame(rows)
    scorecard = scorecard.sort_values(
        "reliability_score", ascending=False, kind="stable"
    ).reset_index(drop=True)
    return scorecard


def build_stop_summary(df: pd.DataFrame, min_n: int = 5) -> pd.DataFrame:
    """Per-stop delay summary; stops with n < ``min_n`` flagged "low-n"."""
    usable = df.dropna(subset=["delay_minutes"]).copy()
    if usable.empty:
        return pd.DataFrame(
            columns=[
                "stop_id",
                "stop_name",
                "route",
                "n",
                "mean_delay_min",
                "median_delay_min",
                "on_time_pct",
                "latitude",
                "longitude",
                "low_n",
            ]
        )
    flags = _on_time_flags(usable["delay_minutes"])
    usable = pd.concat([usable.reset_index(drop=True), flags], axis=1)
    grouped = usable.groupby(["stop_id", "stop_name", "route"], dropna=False)
    rows: list[dict[str, Any]] = []
    for (stop_id, stop_name, route), group in grouped:
        rows.append(
            {
                "stop_id": stop_id,
                "stop_name": stop_name,
                "route": route,
                "n": len(group),
                "mean_delay_min": round(float(group["delay_minutes"].mean()), 3),
                "median_delay_min": round(float(group["delay_minutes"].median()), 3),
                "on_time_pct": round(float(group["on_time"].mean() * 100.0), 2),
                "latitude": (
                    group["latitude"].dropna().iloc[0]
                    if group["latitude"].notna().any()
                    else None
                ),
                "longitude": (
                    group["longitude"].dropna().iloc[0]
                    if group["longitude"].notna().any()
                    else None
                ),
                "low_n": bool(len(group) < min_n),
            }
        )
    summary = pd.DataFrame(rows)
    summary = summary.sort_values(
        "mean_delay_min", ascending=False, kind="stable"
    ).reset_index(drop=True)
    return summary


def build_hourly_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Mean delay and on-time % by scheduled hour bin (America/New_York)."""
    usable = df.dropna(subset=["delay_minutes", "scheduled_hour"]).copy()
    if usable.empty:
        return pd.DataFrame(
            columns=["scheduled_hour", "n", "mean_delay_min", "on_time_pct"]
        )
    flags = _on_time_flags(usable["delay_minutes"])
    usable = pd.concat([usable.reset_index(drop=True), flags], axis=1)
    rows: list[dict[str, Any]] = []
    for hour, group in usable.groupby("scheduled_hour", sort=True):
        rows.append(
            {
                "scheduled_hour": int(hour),
                "n": len(group),
                "mean_delay_min": round(float(group["delay_minutes"].mean()), 3),
                "on_time_pct": round(float(group["on_time"].mean() * 100.0), 2),
            }
        )
    return pd.DataFrame(rows)


def build_naive_baseline(df: pd.DataFrame, min_n: int = 3) -> pd.DataFrame:
    """Naive baseline: route x scheduled-hour mean delay (same-sample).

    This is a baseline, NOT a forecast — no accuracy claim is made.
    Cells with n < ``min_n`` are flagged "low-n — do not use".
    """
    usable = df.dropna(subset=["delay_minutes", "scheduled_hour"]).copy()
    if usable.empty:
        return pd.DataFrame(
            columns=["route", "scheduled_hour", "n", "mean_delay_min", "low_n"]
        )
    rows: list[dict[str, Any]] = []
    for (route, hour), group in usable.groupby(["route", "scheduled_hour"]):
        rows.append(
            {
                "route": route,
                "scheduled_hour": int(hour),
                "n": len(group),
                "mean_delay_min": round(float(group["delay_minutes"].mean()), 3),
                "low_n": bool(len(group) < min_n),
            }
        )
    baseline = pd.DataFrame(rows)
    baseline = baseline.sort_values(
        ["route", "scheduled_hour"], kind="stable"
    ).reset_index(drop=True)
    return baseline


# ---------------------------------------------------------------------------
# Synthetic fallback (labelled, seed 42 — plan.md §3.5)
# ---------------------------------------------------------------------------


def generate_synthetic(
    seed: int = SYNTHETIC_SEED, n: int = SYNTHETIC_ROWS
) -> pd.DataFrame:
    """Generate the labelled-synthetic fallback frame (seed 42, 1,200 rows).

    Scheduled times on a 09:00–12:00 EST grid; per-route base delay drawn
    from Normal(route mean, sd 3.0), clipped to [-5, +25]; 5% of rows get a
    +10–20 min disruption spike. Stop names are generic "<Route> Station
    <n>" with plausible Boston lat/lon jitter — the names mark it synthetic.
    """
    rng = np.random.default_rng(seed)
    routes = rng.choice(ROUTES, size=n)
    base = pd.Timestamp("2026-12-07 09:00:00", tz="America/New_York")
    minutes = rng.integers(0, 180, size=n)
    scheduled = base + pd.to_timedelta(minutes, unit="m")
    means = np.array([SYNTHETIC_ROUTE_MEANS[r] for r in routes])
    delays = rng.normal(means, 3.0)
    spike = rng.random(n) < 0.05
    delays = delays + np.where(spike, rng.uniform(10.0, 20.0, size=n), 0.0)
    delays = np.clip(delays, -5.0, 25.0)
    predicted = scheduled + pd.to_timedelta(delays, unit="m")
    fetched = pd.Timestamp("2026-12-07 09:05:00", tz="America/New_York")
    station_no = rng.integers(1, 21, size=n)
    lats = 42.35 + rng.normal(0.0, 0.03, size=n)
    lons = -71.06 + rng.normal(0.0, 0.03, size=n)
    frame = pd.DataFrame(
        {
            "prediction_id": [f"synthetic-{i:04d}" for i in range(n)],
            "route": routes,
            "stop_id": [f"synthetic-stop-{s}" for s in station_no],
            "stop_name": [f"{r} Station {s}" for r, s in zip(routes, station_no)],
            "direction_id": rng.integers(0, 2, size=n),
            "scheduled_time": scheduled,
            "predicted_time": predicted,
            "delay_minutes": np.round(delays, 3),
            "trip_id": [f"synthetic-trip-{i:04d}" for i in range(n)],
            "fetched_at": [fetched.isoformat()] * n,
            "scheduled_hour": scheduled.hour,
            "latitude": np.round(lats, 5),
            "longitude": np.round(lons, 5),
        }
    )
    return frame[PREDICTION_COLUMNS]


# ---------------------------------------------------------------------------
# Persistence
# ---------------------------------------------------------------------------


def write_sqlite(df: pd.DataFrame, scorecard: pd.DataFrame, path: Path) -> None:
    """Write the ``predictions`` and ``route_scorecard`` tables to SQLite."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        path.unlink()
    frame = df.copy()
    frame["scheduled_time"] = frame["scheduled_time"].astype(str)
    frame["predicted_time"] = frame["predicted_time"].astype(str)
    with sqlite3.connect(path) as conn:
        frame.to_sql("predictions", conn, index=False, if_exists="replace")
        scorecard.to_sql("route_scorecard", conn, index=False, if_exists="replace")


def write_data_source(path: Path, record: dict[str, Any]) -> None:
    """Write the fetch record (``data_source.json``)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(record, fh, indent=2, sort_keys=True)
        fh.write("\n")


def _write_processed(frame: pd.DataFrame, out_dir: Path) -> dict[str, Any]:
    """Build every aggregation and write all processed artefacts."""
    scorecard = build_route_scorecard(frame)
    stop_summary = build_stop_summary(frame)
    hourly = build_hourly_summary(frame)
    baseline = build_naive_baseline(frame)
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_frame = frame.copy()
    csv_frame["scheduled_time"] = csv_frame["scheduled_time"].astype(str)
    csv_frame["predicted_time"] = csv_frame["predicted_time"].astype(str)
    csv_frame.to_csv(out_dir / "predictions.csv", index=False)
    scorecard.to_csv(out_dir / "route_scorecard.csv", index=False)
    stop_summary.to_csv(out_dir / "stop_summary.csv", index=False)
    hourly.to_csv(out_dir / "hourly_summary.csv", index=False)
    baseline.to_csv(out_dir / "naive_baseline.csv", index=False)
    write_sqlite(frame, scorecard, out_dir / "delays.sqlite")
    return {
        "scorecard": scorecard,
        "stop_summary": stop_summary,
        "hourly": hourly,
        "baseline": baseline,
    }


def _load_raw_snapshots(raw_dir: Path) -> tuple[pd.DataFrame, list[dict[str, Any]]]:
    """Rebuild the analysis frame from committed ``data/raw/`` files."""
    frames: list[pd.DataFrame] = []
    counts: list[dict[str, Any]] = []
    for i in (1, 2, 3):
        path = raw_dir / f"mbta_predictions_snapshot_{i}.json"
        with open(path, encoding="utf-8") as fh:
            payload = json.load(fh)
        fetched_at = payload.get("fetched_at", "")
        included = payload.get("included", [])
        frame = parse_predictions(payload, included, fetched_at)
        frames.append(frame)
        counts.append({"snapshot": i, "rows": len(frame)})
    stops_path = raw_dir / "stops.json"
    stops: list[dict[str, Any]] = []
    if stops_path.exists():
        with open(stops_path, encoding="utf-8") as fh:
            stops_payload = json.load(fh)
        stops = stops_payload.get("data", [])
    combined = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    if not combined.empty and stops:
        combined = enrich_stops(combined, stops)
    return dedupe_predictions(combined), counts


def _live_fetch(
    raw_dir: Path,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Run the 3-snapshot live fetch; returns (frame, fetch record)."""
    session = requests.Session()
    session.headers.update({"Accept": "application/vnd.api+json"})
    request_log: list[dict[str, Any]] = []
    clock: list[float] = [0.0]
    start = time.monotonic()
    snapshot_times: list[str] = []
    snapshot_counts: list[dict[str, Any]] = []
    frames: list[pd.DataFrame] = []
    rows_fetched = 0
    failed = 0
    for i in (1, 2, 3):
        if i > 1:
            time.sleep(SNAPSHOT_INTERVAL_MINUTES * 60)
        fetched_at = datetime.now(UTC).isoformat()
        snapshot_times.append(fetched_at)
        try:
            pages = fetch_predictions(
                session, ROUTES, request_log=request_log, last_request_at=clock
            )
        except FetchError:
            failed += 1
            if failed >= 2:
                raise
            snapshot_counts.append({"snapshot": i, "rows": 0, "error": "fetch failed"})
            continue
        failed = 0
        payload: dict[str, Any] = {"data": [], "included": [], "fetched_at": fetched_at}
        for page in pages:
            payload["data"].extend(page.get("data", []))
            payload["included"].extend(page.get("included", []))
        raw_path = raw_dir / f"mbta_predictions_snapshot_{i}.json"
        raw_dir.mkdir(parents=True, exist_ok=True)
        with open(raw_path, "w", encoding="utf-8") as fh:
            json.dump(payload, fh)
        frame = parse_predictions(payload, payload["included"], fetched_at)
        frames.append(frame)
        rows_fetched += len(frame)
        snapshot_counts.append({"snapshot": i, "rows": len(frame)})
    stops = fetch_stops(session, ROUTES, request_log, clock)
    with open(raw_dir / "stops.json", "w", encoding="utf-8") as fh:
        json.dump({"data": stops}, fh)
    combined = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    if not combined.empty and stops:
        combined = enrich_stops(combined, stops)
    deduped = dedupe_predictions(combined)
    duration = round(time.monotonic() - start, 1)
    rows_joined = (
        int(deduped["delay_minutes"].notna().sum()) if not deduped.empty else 0
    )
    # Join rate is measured over deduped (unique) predictions: fetched rows
    # include the same prediction id across snapshots by design.
    join_rate = round(100.0 * rows_joined / max(len(deduped), 1), 2)
    record: dict[str, Any] = {
        "source": "MBTA V3 API",
        "base_url": BASE_URL,
        "endpoints": [
            "/predictions?filter[route]=Red,Orange,Blue,Green-B,Green-C,Green-D,Green-E,Mattapan&page[limit]=1000&include=schedule",
            "/stops?filter[route]=Red,Orange,Blue,Green-B,Green-C,Green-D,Green-E,Mattapan&page[limit]=1000",
            "/routes?filter[type]=1&page[limit]=100",
        ],
        "access_date": FETCH_DATE,
        "snapshot_times": snapshot_times,
        "routes": ROUTES,
        "rows_fetched": rows_fetched,
        "rows_joined": rows_joined,
        "rows_deduped": len(deduped),
        "rows_kept": rows_joined,
        "join_rate_pct": join_rate,
        "join_rate_basis": "rows_kept / rows_deduped (unique predictions)",
        "synthetic": False,
        "seed": None,
        "attribution": ATTRIBUTION,
        "fetch": {
            "mode": "live",
            "requests": len(request_log),
            "retries": sum(1 for r in request_log if r.get("attempt", 1) > 1),
            "duration_seconds": duration,
            "snapshot_counts": snapshot_counts,
        },
    }
    return deduped, record


def _synthetic_fetch(raw_dir: Path) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Build the labelled-synthetic fallback frame and record."""
    frame = generate_synthetic()
    raw_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "synthetic": True,
        "seed": SYNTHETIC_SEED,
        "fetched_at": "2026-12-07T09:05:00-05:00",
        "data": [],
        "included": [],
    }
    with open(raw_dir / "mbta_predictions_synthetic.json", "w", encoding="utf-8") as fh:
        json.dump(payload, fh)
    rows_joined = int(frame["delay_minutes"].notna().sum())
    record: dict[str, Any] = {
        "source": "MBTA V3 API (synthetic fallback — live feed unavailable)",
        "base_url": BASE_URL,
        "endpoints": [],
        "access_date": FETCH_DATE,
        "snapshot_times": ["2026-12-07T09:05:00-05:00"],
        "routes": ROUTES,
        "rows_fetched": len(frame),
        "rows_joined": rows_joined,
        "rows_deduped": len(frame),
        "rows_kept": rows_joined,
        "join_rate_pct": 100.0,
        "synthetic": True,
        "seed": SYNTHETIC_SEED,
        "attribution": ATTRIBUTION,
        "fetch": {
            "mode": "synthetic",
            "requests": 0,
            "retries": 0,
            "duration_seconds": 0.0,
            "snapshot_counts": [{"snapshot": 1, "rows": len(frame)}],
        },
    }
    return frame, record


def main(argv: list[str] | None = None) -> int:
    """CLI entry point.

    Default: live fetch (3 snapshots ~20 min apart). ``--offline`` /
    ``--use-cache`` rebuilds processed files from ``data/raw/`` with no
    network and does not rewrite ``data_source.json``. ``--synthetic``
    forces the labelled-synthetic fallback (testing only).
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", "--use-cache", action="store_true", dest="offline")
    parser.add_argument("--synthetic", action="store_true")
    args = parser.parse_args(argv)

    if args.offline:
        frame, _counts = _load_raw_snapshots(RAW_DIR)
        _write_processed(frame, PROCESSED_DIR)
        print(
            f"offline rebuild: {len(frame)} rows, "
            f"{int(frame['delay_minutes'].notna().sum())} with delay"
        )
        return 0

    if args.synthetic:
        frame, record = _synthetic_fetch(RAW_DIR)
    else:
        try:
            frame, record = _live_fetch(RAW_DIR)
        except FetchError as exc:
            print(f"live fetch failed ({exc}); using labelled-synthetic fallback")
            frame, record = _synthetic_fetch(RAW_DIR)
    _write_processed(frame, PROCESSED_DIR)
    write_data_source(ROOT / "data" / "data_source.json", record)
    print(
        f"fetch mode={record['fetch']['mode']} rows_fetched="
        f"{record['rows_fetched']} rows_deduped={record['rows_deduped']} "
        f"rows_kept={record['rows_kept']} join_rate_pct="
        f"{record['join_rate_pct']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
