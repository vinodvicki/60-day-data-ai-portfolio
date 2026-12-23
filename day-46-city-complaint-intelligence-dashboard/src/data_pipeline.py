"""Day 46 pipeline: NYC 311 November 2026 cohort (Socrata erm2-nwe9).

Two layers from one endpoint (plan.md sections 2-4):
- Layer A: exact SoQL aggregates over the full November 2026 cohort.
- Layer B: deterministic 5% row sample (unique_key % 20 = 0) for
  distributions, slim privacy allowlist, coordinates rounded to 3 dp
  before any file write.

Default run = live fetch (12 requests) + processed build.
``--offline`` rebuilds processed CSVs from the committed raw cache with
no network, byte-identically, and never touches data_source.json.
"""

from __future__ import annotations

import argparse
import gzip
import json
import os
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import pandas as pd
import requests

try:
    from src import metrics
except ImportError:  # pragma: no cover - direct script execution
    import metrics  # type: ignore[no-redef]

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
DATA_SOURCE = ROOT / "data" / "data_source.json"

ENDPOINT = "https://data.cityofnewyork.us/resource/erm2-nwe9.json"
DATASET_ID = "erm2-nwe9"
COHORT_WHERE = (
    "created_date >= '2026-11-01T00:00:00' " "AND created_date < '2026-12-01T00:00:00'"
)
SAMPLE_WHERE = COHORT_WHERE + " AND unique_key::number % 20 = 0"
ATTRIBUTION = (
    "Source: NYC Open Data, 311 Service Requests from 2020 to Present "
    "(erm2-nwe9), accessed {date}; filtering/sampling described in "
    "data/README.md"
)
# Fields fetched for the row sample (allowlist, exhaustive). Raw
# latitude/longitude are rounded to latitude_r3/longitude_r3 and the
# raw precision is dropped before any file or log write.
SAMPLE_FETCH_FIELDS = [
    "unique_key",
    "created_date",
    "closed_date",
    "agency",
    "complaint_type",
    "descriptor",
    "location_type",
    "incident_zip",
    "borough",
    "status",
    "open_data_channel_type",
    "latitude",
    "longitude",
]
SAMPLE_COLUMNS = [
    "unique_key",
    "created_date",
    "closed_date",
    "agency",
    "complaint_type",
    "descriptor",
    "location_type",
    "incident_zip",
    "borough",
    "status",
    "open_data_channel_type",
    "latitude_r3",
    "longitude_r3",
]
EXCLUDED_FIELDS = [
    "incident_address",
    "street_name",
    "cross_street_1",
    "cross_street_2",
    "intersection_street_1",
    "intersection_street_2",
    "landmark",
    "park_facility_name",
    "bbl",
    "location",
    "x_coordinate_state_plane",
    "y_coordinate_state_plane",
    "taxi_pick_up_location",
    "resolution_description",
    "descriptor_2",
    "city",
    "address_type",
    "facility_type",
    "community_board",
    "council_district",
    "police_precinct",
    "resolution_action_updated_date",
    "due_date",
]
STATUSES = ["Closed", "Open", "In Progress", "Assigned", "Pending", "Unspecified"]


def build_queries(fetch_local: datetime) -> list[dict[str, Any]]:
    """The 12 frozen Socrata query parameter sets (plan.md section 3)."""
    fetch_str = fetch_local.strftime("%Y-%m-%dT%H:%M:%S")
    dq_select = ", ".join(
        [
            (
                "sum(case(status = 'Closed' AND closed_date IS NOT NULL "
                "AND closed_date < created_date, 1, true, 0)) "
                "as closed_before_created"
            ),
            (
                "sum(case(status = 'Closed' AND closed_date IS NULL, 1, "
                "true, 0)) as closed_without_date"
            ),
            (
                "sum(case(status != 'Closed' AND closed_date IS NOT NULL, "
                "1, true, 0)) as not_closed_with_date"
            ),
            (
                f"sum(case(closed_date > '{fetch_str}', 1, true, 0)) "
                "as closed_after_fetch"
            ),
            "sum(case(latitude IS NULL, 1, true, 0)) as null_latitude",
            "sum(case(incident_zip IS NULL, 1, true, 0)) as null_zip",
            "sum(case(due_date IS NOT NULL, 1, true, 0)) as due_date_present",
            (
                "sum(case(borough = 'Unspecified', 1, true, 0)) "
                "as borough_unspecified"
            ),
        ]
    )

    def group_query(
        name: str, select: str, group: str, order: str, raw_file: str | None
    ) -> dict[str, Any]:
        return {
            "name": name,
            "raw_file": raw_file,
            "params": {
                "$select": select,
                "$where": COHORT_WHERE,
                "$group": group,
                "$order": order,
                "$limit": "50000",
            },
        }

    return [
        {
            "name": "cohort_count",
            "raw_file": None,
            "params": {
                "$select": "count(*) as n",
                "$where": COHORT_WHERE,
                "$limit": "50000",
            },
        },
        group_query(
            "agency_status",
            "agency, status, count(*) as n",
            "agency, status",
            "agency ASC, status ASC",
            "agency_status.csv",
        ),
        group_query(
            "agency_complaint_raw",
            "agency, complaint_type, count(*) as n",
            "agency, complaint_type",
            "agency ASC, complaint_type ASC",
            "agency_complaint_raw.csv",
        ),
        group_query(
            "borough_complaint_raw",
            "borough, complaint_type, count(*) as n",
            "borough, complaint_type",
            "borough ASC, complaint_type ASC",
            "borough_complaint_raw.csv",
        ),
        group_query(
            "borough_status",
            "borough, status, count(*) as n",
            "borough, status",
            "borough ASC, status ASC",
            "borough_status.csv",
        ),
        {
            "name": "daily_created",
            "raw_file": "daily_created.csv",
            "params": {
                "$select": "date_trunc_ymd(created_date) as day, count(*) as n",
                "$where": COHORT_WHERE,
                "$group": "day",
                "$order": "day ASC",
                "$limit": "50000",
            },
        },
        group_query(
            "zip_counts",
            "incident_zip, count(*) as n",
            "incident_zip",
            "incident_zip ASC",
            "zip_counts.csv",
        ),
        group_query(
            "channel_counts",
            "open_data_channel_type, count(*) as n",
            "open_data_channel_type",
            "open_data_channel_type ASC",
            "channel_counts.csv",
        ),
        group_query(
            "agency_lookup",
            "agency, agency_name, count(*) as n",
            "agency, agency_name",
            "agency ASC, agency_name ASC",
            "agency_lookup.csv",
        ),
        {
            "name": "data_quality_exact",
            "raw_file": None,
            "params": {
                "$select": dq_select,
                "$where": COHORT_WHERE,
                "$limit": "50000",
            },
        },
        {
            "name": "sample_count",
            "raw_file": None,
            "params": {
                "$select": "count(*) as n",
                "$where": SAMPLE_WHERE,
                "$limit": "50000",
            },
        },
        {
            "name": "sample_rows",
            "raw_file": "nyc311_nov2026_sample.csv.gz",
            "params": {
                "$select": ", ".join(SAMPLE_FETCH_FIELDS),
                "$where": SAMPLE_WHERE,
                "$order": "created_date ASC, unique_key ASC",
                "$limit": "50000",
            },
        },
    ]


def fetch_json(
    params: dict[str, str],
    session: requests.Session | None = None,
    max_attempts: int = 3,
    sleep: Any = time.sleep,
) -> list[dict[str, Any]]:
    """One Socrata GET with bounded retry on 429/5xx (plan.md section 3)."""
    headers = {"User-Agent": "day46-city-complaint-dashboard/1.0"}
    token = os.environ.get("SOCRATA_APP_TOKEN")
    if token:
        headers["X-App-Token"] = token
    client = session or requests.Session()
    last_error: Exception | None = None
    for attempt in range(max_attempts):
        try:
            response = client.get(ENDPOINT, params=params, headers=headers, timeout=120)
        except requests.RequestException as exc:  # network error: retry
            last_error = exc
            if attempt < max_attempts - 1:
                sleep(2**attempt * 2)
            continue
        if response.status_code == 200:
            payload = response.json()
            if not isinstance(payload, list):
                raise RuntimeError(f"Unexpected Socrata payload: {type(payload)}")
            return payload
        if response.status_code in (429, 500, 502, 503, 504):
            last_error = RuntimeError(
                f"Socrata HTTP {response.status_code}: {response.text[:200]}"
            )
            if attempt < max_attempts - 1:
                sleep(2**attempt * 5)
            continue
        raise RuntimeError(
            f"Socrata HTTP {response.status_code}: {response.text[:500]}"
        )
    raise RuntimeError(f"Socrata fetch failed after {max_attempts} tries: {last_error}")


def records_frame(rows: list[dict[str, Any]], fields: list[str]) -> pd.DataFrame:
    """Build a frame against a fixed schema (Socrata omits null fields)."""
    records = [{field: row.get(field) for field in fields} for row in rows]
    return pd.DataFrame(records, columns=fields)


def assert_group_sum(name: str, total: int, cohort_n: int) -> None:
    """Fail loudly when a Layer A group-by does not sum to the cohort."""
    if total != cohort_n:
        raise AssertionError(f"{name} sums to {total}, cohort count is {cohort_n}")


def assert_sample(sample: pd.DataFrame, sample_count: int, cohort_n: int) -> None:
    """Sample assertions: count, share, uniqueness, modulo, window."""
    if len(sample) != sample_count:
        raise AssertionError(
            f"sample rows fetched {len(sample)} != sample count {sample_count}"
        )
    share = len(sample) / cohort_n if cohort_n else 0.0
    if not 0.045 <= share <= 0.055:
        raise AssertionError(f"sample share {share:.4f} outside [4.5%, 5.5%]")
    keys = sample["unique_key"].astype(int)
    if keys.duplicated().any():
        raise AssertionError("duplicate unique_key in sample")
    if not bool((keys % 20 == 0).all()):
        raise AssertionError("sample row with unique_key % 20 != 0")
    created = pd.to_datetime(sample["created_date"])
    if not bool(((created >= "2026-11-01") & (created < "2026-12-01")).all()):
        raise AssertionError("sample created_date outside November 2026")
    if list(sample.columns) != SAMPLE_COLUMNS:
        raise AssertionError(f"sample columns {list(sample.columns)} != allowlist")
    for column in ("latitude_r3", "longitude_r3"):
        values = sample[column].dropna()
        if not bool(((values * 1000).round() == (values * 1000).round(6)).all()):
            raise AssertionError(f"{column} has more than 3 decimal places")


def sample_frame(rows: list[dict[str, Any]]) -> pd.DataFrame:
    """Slim sample frame; coordinates rounded to 3 dp, raw precision dropped."""
    frame = records_frame(rows, SAMPLE_FETCH_FIELDS)
    frame["unique_key"] = frame["unique_key"].astype(int)
    for raw_col, out_col in (
        ("latitude", "latitude_r3"),
        ("longitude", "longitude_r3"),
    ):
        frame[out_col] = pd.to_numeric(frame[raw_col], errors="coerce").round(3)
    frame = frame.drop(columns=["latitude", "longitude"])
    frame = (
        frame[SAMPLE_COLUMNS]
        .sort_values(["created_date", "unique_key"])
        .reset_index(drop=True)
    )
    return frame


def write_csv(frame: pd.DataFrame, path: Path, float_format: str = "%.6f") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(path, index=False, float_format=float_format, lineterminator="\n")


def write_sample_gzip(frame: pd.DataFrame, path: Path) -> None:
    """Deterministic gzip (mtime=0), coordinates at exactly 3 dp."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with (
        open(path, "wb") as raw_handle,
        gzip.GzipFile(filename="", mode="wb", fileobj=raw_handle, mtime=0) as gz,
    ):
        frame.to_csv(gz, index=False, float_format="%.3f", lineterminator="\n")


def read_sample(path: Path) -> pd.DataFrame:
    """Read the committed sample, ZIP and keys kept as text/int exactly."""
    frame = pd.read_csv(
        path,
        dtype={"incident_zip": str, "unique_key": int},
        keep_default_na=False,
        na_values={
            "closed_date": [""],
            "descriptor": [""],
            "location_type": [""],
            "incident_zip": [""],
            "latitude_r3": [""],
            "longitude_r3": [""],
        },
    )
    return frame


def resolve_agency_names(lookup: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """Highest-count agency_name per agency (tie: alphabetical).

    Returns (agency, agency_name) frame and the number of variant rows
    beyond one per agency.
    """
    ordered = lookup.sort_values(
        ["agency", "n", "agency_name"], ascending=[True, False, True]
    )
    picked = ordered.drop_duplicates("agency")[["agency", "agency_name"]]
    variants = int(len(lookup) - lookup["agency"].nunique())
    return picked.reset_index(drop=True), variants


def _status_pivot(frame: pd.DataFrame, index: str) -> pd.DataFrame:
    pivot = frame.pivot_table(
        index=index, columns="status", values="n", aggfunc="sum", fill_value=0
    )
    for status in STATUSES:
        if status not in pivot.columns:
            pivot[status] = 0
    return pivot[STATUSES].astype(int)


def _top_complaints(
    grouped: pd.DataFrame,
    group_col: str,
    mapping: pd.DataFrame,
    cohort_n: int,
    top_n: int = 5,
) -> pd.DataFrame:
    frame = grouped.merge(
        mapping.drop(columns=["n"]),
        left_on="complaint_type",
        right_on="complaint_type_raw",
        how="left",
    )
    frame = (
        frame.groupby([group_col, "complaint_key", "display_label"], as_index=False)[
            "n"
        ]
        .sum()
        .rename(columns={"display_label": "complaint_type", "n": "cohort_n"})
    )
    totals = frame.groupby(group_col)["cohort_n"].transform("sum")
    frame["share_of_group"] = frame["cohort_n"] / totals
    frame["share_of_cohort"] = frame["cohort_n"] / cohort_n
    frame = frame.sort_values(
        [group_col, "cohort_n", "complaint_type"],
        ascending=[True, False, True],
    )
    frame["rank"] = frame.groupby(group_col).cumcount() + 1
    frame = frame[frame["rank"] <= top_n]
    columns = [
        group_col,
        "rank",
        "complaint_key",
        "complaint_type",
        "cohort_n",
        "share_of_group",
        "share_of_cohort",
    ]
    return frame[columns].sort_values([group_col, "rank"]).reset_index(drop=True)


def build_processed(root: Path = ROOT) -> dict[str, pd.DataFrame]:
    """Build all 15 processed CSVs from committed raw + data_source.json."""
    raw_dir = root / "data" / "raw"
    processed_dir = root / "data" / "processed"
    source = json.loads((root / "data" / "data_source.json").read_text())
    cohort_n = int(source["cohort_rows"])
    fetch_local = datetime.fromisoformat(source["fetched_at_america_new_york"])

    # keep_default_na=False: literal values such as ZIP "N/A" are data,
    # not missing values; only the empty string means null in raw CSVs.
    agency_status = pd.read_csv(raw_dir / "agency_status.csv", keep_default_na=False)
    agency_complaint = pd.read_csv(
        raw_dir / "agency_complaint_raw.csv", keep_default_na=False
    )
    borough_complaint = pd.read_csv(
        raw_dir / "borough_complaint_raw.csv", keep_default_na=False
    )
    borough_status = pd.read_csv(raw_dir / "borough_status.csv", keep_default_na=False)
    daily = pd.read_csv(raw_dir / "daily_created.csv", keep_default_na=False)
    zip_counts = pd.read_csv(
        raw_dir / "zip_counts.csv", dtype={"incident_zip": str}, keep_default_na=False
    )
    channel_counts = pd.read_csv(raw_dir / "channel_counts.csv", keep_default_na=False)
    lookup = pd.read_csv(raw_dir / "agency_lookup.csv", keep_default_na=False)
    sample = read_sample(raw_dir / "nyc311_nov2026_sample.csv.gz")
    for frame in (
        agency_status,
        agency_complaint,
        borough_complaint,
        borough_status,
        daily,
        zip_counts,
        channel_counts,
        lookup,
    ):
        frame["n"] = frame["n"].astype(int)

    names, name_variants = resolve_agency_names(lookup)

    # Complaint normalisation from exact agency x complaint counts.
    raw_complaint = agency_complaint.groupby("complaint_type", as_index=False)[
        "n"
    ].sum()
    mapping = metrics.resolve_display_labels(raw_complaint)
    complaint_mapping = (
        mapping.rename(columns={"n": "cohort_n"})
        .sort_values(
            ["complaint_key", "cohort_n", "complaint_type_raw"],
            ascending=[True, False, True],
        )
        .reset_index(drop=True)
    )

    complaint_summary = (
        mapping.groupby(["complaint_key", "display_label"], as_index=False)
        .agg(cohort_n=("n", "sum"), raw_variant_count=("complaint_type_raw", "count"))
        .rename(columns={"display_label": "complaint_type"})
        .sort_values(["cohort_n", "complaint_type"], ascending=[False, True])
        .reset_index(drop=True)
    )
    complaint_summary["share"] = complaint_summary["cohort_n"] / cohort_n
    complaint_summary["rank"] = range(1, len(complaint_summary) + 1)
    complaint_summary = complaint_summary[
        [
            "rank",
            "complaint_key",
            "complaint_type",
            "cohort_n",
            "share",
            "raw_variant_count",
        ]
    ]

    # Agency summary (exact).
    pivot = _status_pivot(agency_status, "agency")
    agency_summary = pivot.reset_index().rename(
        columns={
            "Closed": "closed_n",
            "Open": "open_n",
            "In Progress": "in_progress_n",
            "Assigned": "assigned_n",
            "Pending": "pending_n",
            "Unspecified": "unspecified_n",
        }
    )
    agency_summary["cohort_n"] = agency_summary[
        [
            "closed_n",
            "open_n",
            "in_progress_n",
            "assigned_n",
            "pending_n",
            "unspecified_n",
        ]
    ].sum(axis=1)
    agency_summary["backlog_n"] = (
        agency_summary["cohort_n"] - agency_summary["closed_n"]
    )
    agency_summary["share"] = agency_summary["cohort_n"] / cohort_n
    agency_summary["pct_still_open"] = (
        agency_summary["backlog_n"] / agency_summary["cohort_n"]
    )
    agency_summary = agency_summary.merge(names, on="agency", how="left")
    agency_summary = agency_summary.sort_values(
        ["cohort_n", "agency"], ascending=[False, True]
    ).reset_index(drop=True)
    agency_summary = agency_summary[
        [
            "agency",
            "agency_name",
            "cohort_n",
            "share",
            "closed_n",
            "backlog_n",
            "pct_still_open",
            "open_n",
            "in_progress_n",
            "assigned_n",
            "pending_n",
            "unspecified_n",
        ]
    ]

    borough_pivot = _status_pivot(borough_status, "borough")
    borough_summary = borough_pivot.reset_index().rename(columns={"Closed": "closed_n"})
    borough_summary["cohort_n"] = borough_summary[
        ["closed_n"] + [s for s in STATUSES if s != "Closed"]
    ].sum(axis=1)
    borough_summary["backlog_n"] = (
        borough_summary["cohort_n"] - borough_summary["closed_n"]
    )
    borough_summary["share"] = borough_summary["cohort_n"] / cohort_n
    borough_summary["pct_still_open"] = (
        borough_summary["backlog_n"] / borough_summary["cohort_n"]
    )
    borough_summary = (
        borough_summary[
            ["borough", "cohort_n", "share", "closed_n", "backlog_n", "pct_still_open"]
        ]
        .sort_values(["cohort_n", "borough"], ascending=[False, True])
        .reset_index(drop=True)
    )

    agency_top = _top_complaints(agency_complaint, "agency", mapping, cohort_n)
    agency_top = agency_top.rename(columns={"share_of_group": "share_of_agency"})
    borough_top = _top_complaints(borough_complaint, "borough", mapping, cohort_n)
    borough_top = borough_top.rename(columns={"share_of_group": "share_of_borough"})

    zip_summary = zip_counts.copy()
    zip_summary["incident_zip"] = zip_summary["incident_zip"].replace("", "Unknown")
    zip_summary = zip_summary.rename(columns={"n": "cohort_n"})
    zip_summary["share"] = zip_summary["cohort_n"] / cohort_n
    known = zip_summary[zip_summary["incident_zip"] != "Unknown"].sort_values(
        ["cohort_n", "incident_zip"], ascending=[False, True]
    )
    known = known.assign(rank=range(1, len(known) + 1))
    unknown = zip_summary[zip_summary["incident_zip"] == "Unknown"].assign(
        rank=pd.Series(dtype=float)
    )
    zip_summary = pd.concat([known, unknown], ignore_index=True)[
        ["rank", "incident_zip", "cohort_n", "share"]
    ]

    days = pd.date_range("2026-11-01", "2026-11-30", freq="D")
    daily_map = {
        str(day)[:10]: int(n) for day, n in zip(daily["day"], daily["n"], strict=True)
    }
    daily_trend = pd.DataFrame(
        {
            "date": [d.strftime("%Y-%m-%d") for d in days],
            "weekday": [d.strftime("%a") for d in days],
            "cohort_n": [daily_map.get(d.strftime("%Y-%m-%d"), 0) for d in days],
        }
    )
    daily_trend["share"] = daily_trend["cohort_n"] / cohort_n
    daily_trend["trailing_7d_mean"] = (
        daily_trend["cohort_n"].rolling(window=7, min_periods=1).mean()
    )

    channel_summary = (
        channel_counts.rename(
            columns={"open_data_channel_type": "channel", "n": "cohort_n"}
        )
        .sort_values(["cohort_n", "channel"], ascending=[False, True])
        .reset_index(drop=True)
    )
    channel_summary["share"] = channel_summary["cohort_n"] / cohort_n
    channel_summary = channel_summary[["channel", "cohort_n", "share"]]

    # Sample-derived metrics.
    sample = sample.copy()
    sample["created_dt"] = pd.to_datetime(sample["created_date"])
    sample["closed_dt"] = pd.to_datetime(sample["closed_date"])
    classes = [
        metrics.classify_response(
            row.status,
            row.created_dt.to_pydatetime() if pd.notna(row.created_dt) else None,
            row.closed_dt.to_pydatetime() if pd.notna(row.closed_dt) else None,
            fetch_local,
        )
        for row in sample.itertuples()
    ]
    sample["response_class"] = classes
    sample["duration_days"] = (
        sample["closed_dt"] - sample["created_dt"]
    ).dt.total_seconds() / 86400.0
    sample.loc[sample["response_class"] != "valid_closed", "duration_days"] = float(
        "nan"
    )
    sample["is_backlog"] = sample["status"].isin(metrics.BACKLOG_STATUSES)
    sample["age_days"] = (
        pd.Timestamp(fetch_local) - sample["created_dt"]
    ).dt.total_seconds() / 86400.0
    sample["complaint_key"] = sample["complaint_type"].map(metrics.normalise_key)

    agency_rows: list[dict[str, Any]] = []
    backlog_rows: list[dict[str, Any]] = []
    threshold_rows: list[dict[str, Any]] = []

    def threshold_row(
        group_type: str, group: str, subset: pd.DataFrame
    ) -> dict[str, Any]:
        stats = metrics.closure_thresholds(
            subset["duration_days"], len(subset), subset["created_dt"], fetch_local
        )
        cutoff = (fetch_local - pd.Timedelta(days=30)).strftime("%Y-%m-%dT%H:%M:%S")
        return {
            "group_type": group_type,
            "group": group,
            "sampled_n": len(subset),
            "invalid_n": int(
                subset["response_class"]
                .isin(
                    [
                        "closed_before_created",
                        "closed_without_date",
                        "not_closed_with_date",
                        "closed_after_fetch",
                    ]
                )
                .sum()
            ),
            "closed_within_1d_n": int(stats["closed_within_1d_n"]),
            "share_1d": stats["share_1d"],
            "closed_within_3d_n": int(stats["closed_within_3d_n"]),
            "share_3d": stats["share_3d"],
            "closed_within_7d_n": int(stats["closed_within_7d_n"]),
            "share_7d": stats["share_7d"],
            "closed_within_14d_n": int(stats["closed_within_14d_n"]),
            "share_14d": stats["share_14d"],
            "subset_30d_n": int(stats["subset_30d_n"]),
            "subset_created_le": cutoff,
            "closed_within_30d_n": int(stats["closed_within_30d_n"]),
            "share_30d_subset": stats["share_30d_subset"],
        }

    threshold_rows.append(threshold_row("overall", "ALL", sample))
    exact_backlog = agency_summary.set_index("agency")["backlog_n"].to_dict()
    for agency in agency_summary["agency"]:
        subset = sample[sample["agency"] == agency]
        response = metrics.response_summary(subset["duration_days"])
        backlog_subset = subset[subset["is_backlog"]]
        age = metrics.backlog_age_summary(backlog_subset["age_days"])
        response_suppressed = metrics.is_suppressed(int(response["valid_closed_n"]))
        backlog_suppressed = metrics.is_suppressed(int(age["sampled_backlog_n"]))
        agency_rows.append(
            {
                "agency": agency,
                "sampled_n": len(subset),
                "valid_closed_n": int(response["valid_closed_n"]),
                "median_response_days": (
                    float("nan") if response_suppressed else response["median_days"]
                ),
                "p90_response_days": (
                    float("nan") if response_suppressed else response["p90_days"]
                ),
                "mean_response_days": (
                    float("nan") if response_suppressed else response["mean_days"]
                ),
                "response_suppressed_n_lt_30": int(response_suppressed),
                "sampled_backlog_n": int(age["sampled_backlog_n"]),
                "median_backlog_age_days": (
                    float("nan") if backlog_suppressed else age["median_age_days"]
                ),
                "p90_backlog_age_days": (
                    float("nan") if backlog_suppressed else age["p90_age_days"]
                ),
                "backlog_suppressed_n_lt_30": int(backlog_suppressed),
            }
        )
        backlog_rows.append(
            {
                "agency": agency,
                "exact_backlog_n": int(exact_backlog[agency]),
                "sampled_backlog_n": int(age["sampled_backlog_n"]),
                "median_age_days": (
                    float("nan") if backlog_suppressed else age["median_age_days"]
                ),
                "p90_age_days": (
                    float("nan") if backlog_suppressed else age["p90_age_days"]
                ),
                "bucket_le30_n": int(age["bucket_le30_n"]),
                "bucket_le30_share": age["bucket_le30_share"],
                "bucket_31_45_n": int(age["bucket_31_45_n"]),
                "bucket_31_45_share": age["bucket_31_45_share"],
                "bucket_gt45_n": int(age["bucket_gt45_n"]),
                "bucket_gt45_share": age["bucket_gt45_share"],
                "suppressed_n_lt_30": int(backlog_suppressed),
            }
        )
        threshold_rows.append(threshold_row("agency", agency, subset))

    agency_sample_metrics = pd.DataFrame(agency_rows)
    backlog_age = pd.DataFrame(backlog_rows)
    closure = pd.DataFrame(threshold_rows)

    cells, suppressed_cells, suppressed_sampled = metrics.grid_cells(
        sample["latitude_r3"], sample["longitude_r3"]
    )
    grid = cells.copy()
    grid["approx_cohort_n"] = grid["sampled_n"] * 20
    grid = grid[["lat_cell", "lon_cell", "sampled_n", "approx_cohort_n"]]

    # Sample-vs-exact validation.
    exact_agency = agency_summary.set_index("agency")["cohort_n"]
    exact_borough = borough_summary.set_index("borough")["cohort_n"]
    exact_status = agency_status.groupby("status")["n"].sum()
    exact_channel = channel_summary.set_index("channel")["cohort_n"]
    top10 = complaint_summary.head(10)
    exact_complaint = top10.set_index("complaint_type")["cohort_n"]
    # Sample complaint shares use the display label for the top-10 types;
    # denominator for exact is the full cohort, for sample the full sample.
    display_by_key = dict(
        zip(mapping["complaint_key"], mapping["display_label"], strict=False)
    )
    sample["complaint_display"] = sample["complaint_key"].map(display_by_key)
    sample_complaint = sample["complaint_display"].value_counts()
    sample_complaint_top = sample_complaint.reindex(exact_complaint.index).fillna(0)
    validation = pd.concat(
        [
            metrics.validation_rows(
                "agency", exact_agency, sample["agency"].value_counts()
            ),
            metrics.validation_rows(
                "borough", exact_borough, sample["borough"].value_counts()
            ),
            metrics.validation_rows(
                "status", exact_status, sample["status"].value_counts()
            ),
            metrics.validation_rows(
                "channel",
                exact_channel,
                sample["open_data_channel_type"].value_counts(),
            ),
            metrics.validation_rows(
                "complaint_top10", exact_complaint, sample_complaint_top
            ),
        ],
        ignore_index=True,
    )
    # validation_rows renormalises complaint_top10 over the top-10 total;
    # recompute that block against full cohort/sample denominators.
    mask = validation["dimension"] == "complaint_top10"
    validation.loc[mask, "exact_share"] = validation.loc[mask, "exact_n"] / cohort_n
    validation.loc[mask, "sample_share"] = validation.loc[mask, "sampled_n"] / len(
        sample
    )
    validation.loc[mask, "diff_pp"] = (
        validation.loc[mask, "sample_share"] - validation.loc[mask, "exact_share"]
    ) * 100.0
    validation.loc[mask, "abs_diff_pp"] = validation.loc[mask, "diff_pp"].abs()
    validation = validation.sort_values(
        ["dimension", "abs_diff_pp", "group"], ascending=[True, False, True]
    ).reset_index(drop=True)

    # Data quality: exact conditional counts (stored at fetch) + sample rows.
    dq_exact: dict[str, Any] = source.get("data_quality_exact", {})
    dq_source = str(dq_exact.get("source", "exact"))
    class_counts = sample["response_class"].value_counts().to_dict()
    dq_rows: list[dict[str, Any]] = []

    def dq_row(
        check: str, source_label: str, count: int, denominator: int, note: str
    ) -> None:
        dq_rows.append(
            {
                "check": check,
                "source": source_label,
                "count": int(count),
                "share": metrics.share(count, denominator),
                "note": note,
            }
        )

    for check, note in [
        ("closed_before_created", "status Closed, closed_date < created_date"),
        ("closed_without_date", "status Closed, closed_date null"),
        (
            "not_closed_with_date",
            ("not Closed but closed_date present; " "status is authoritative"),
        ),
        ("closed_after_fetch", "closed_date after fetch instant"),
        ("null_latitude", "excluded from grid cells"),
        ("null_zip", "processed as ZIP category Unknown"),
        ("due_date_present", "too sparse for SLA analysis; not fetched per row"),
        ("borough_unspecified", "kept as its own borough category"),
    ]:
        if check in dq_exact:
            dq_row(check, dq_source, int(dq_exact[check]), cohort_n, note)
    for check in [
        "valid_closed",
        "closed_before_created",
        "closed_without_date",
        "not_closed_with_date",
        "closed_after_fetch",
        "not_closed",
    ]:
        dq_row(
            f"sample_{check}",
            "sample",
            int(class_counts.get(check, 0)),
            len(sample),
            "5% sample response classification",
        )
    dq_row(
        "sample_null_coordinates",
        "sample",
        int(sample["latitude_r3"].isna().sum()),
        len(sample),
        "excluded from grid cells",
    )
    dq_row(
        "sample_null_zip",
        "sample",
        int(sample["incident_zip"].isna().sum()),
        len(sample),
        "ZIP kept as text; null in sample",
    )
    dq_row(
        "agency_name_variant_rows",
        "exact",
        name_variants,
        cohort_n,
        "extra agency x agency_name rows beyond one per agency",
    )
    dq_row(
        "grid_suppressed_cells",
        "sample",
        suppressed_cells,
        len(sample),
        "0.01-degree cells with sampled count < 5 suppressed",
    )
    dq_row(
        "grid_suppressed_sampled_requests",
        "sample",
        suppressed_sampled,
        len(sample),
        "sampled requests inside suppressed grid cells",
    )
    dq_row(
        "raw_complaint_types",
        "exact",
        int(raw_complaint["complaint_type"].nunique()),
        cohort_n,
        "distinct raw complaint_type values before normalisation",
    )
    dq_row(
        "normalised_complaint_types",
        "exact",
        int(complaint_summary["complaint_key"].nunique()),
        cohort_n,
        "distinct upper/trim complaint keys after normalisation",
    )
    dq_row(
        "sample_validation_max_abs_diff_pp_x1000",
        "sample",
        round(metrics.max_abs_diff_pp(validation) * 1000),
        len(sample),
        "max |sample share - exact share| in pp, multiplied by 1000",
    )
    data_quality = pd.DataFrame(dq_rows)

    outputs = {
        "agency_summary.csv": agency_summary,
        "agency_sample_metrics.csv": agency_sample_metrics,
        "complaint_summary.csv": complaint_summary,
        "complaint_mapping.csv": complaint_mapping,
        "agency_top_complaints.csv": agency_top,
        "borough_summary.csv": borough_summary,
        "borough_top_complaints.csv": borough_top,
        "zip_summary.csv": zip_summary,
        "daily_trend.csv": daily_trend,
        "channel_summary.csv": channel_summary,
        "closure_thresholds.csv": closure,
        "backlog_age_by_agency.csv": backlog_age,
        "grid_cells.csv": grid,
        "sample_validation.csv": validation,
        "data_quality.csv": data_quality,
    }
    processed_dir.mkdir(parents=True, exist_ok=True)
    for filename, frame in outputs.items():
        write_csv(frame, processed_dir / filename)
    return outputs


def _aggregate_frame(rows: list[dict[str, Any]], fields: list[str]) -> pd.DataFrame:
    frame = records_frame(rows, fields)
    frame["n"] = frame["n"].astype(int)
    return frame


def live_fetch(root: Path = ROOT) -> dict[str, Any]:
    """Run the 12 live requests, assert, then write raw + processed."""
    fetch_utc = datetime.now(UTC)
    fetch_local = fetch_utc.astimezone(ZoneInfo("America/New_York")).replace(
        tzinfo=None
    )
    queries = build_queries(fetch_local)
    by_name = {q["name"]: q for q in queries}
    session = requests.Session()

    def get(name: str) -> list[dict[str, Any]]:
        return fetch_json(by_name[name]["params"], session=session)

    cohort_n = int(get("cohort_count")[0]["n"])
    raw_frames: dict[str, pd.DataFrame] = {}
    specs = {
        "agency_status": ["agency", "status", "n"],
        "agency_complaint_raw": ["agency", "complaint_type", "n"],
        "borough_complaint_raw": ["borough", "complaint_type", "n"],
        "borough_status": ["borough", "status", "n"],
        "daily_created": ["day", "n"],
        "zip_counts": ["incident_zip", "n"],
        "channel_counts": ["open_data_channel_type", "n"],
        "agency_lookup": ["agency", "agency_name", "n"],
    }
    for name, fields in specs.items():
        frame = _aggregate_frame(get(name), fields)
        assert_group_sum(name, int(frame["n"].sum()), cohort_n)
        raw_frames[name] = frame

    dq_exact: dict[str, Any]
    try:
        dq_rows = get("data_quality_exact")
        dq_exact = {k: int(v) for k, v in dq_rows[0].items()}
        dq_exact["source"] = "exact"
    except RuntimeError as exc:
        # Plan S9.1 fallback: DQ counts from the sample, labelled as such.
        print(f"data-quality query failed ({exc}); using sample fallback")
        dq_exact = {"source": "sample_fallback"}

    sample_count = int(get("sample_count")[0]["n"])
    sample = sample_frame(get("sample_rows"))
    assert_sample(sample, sample_count, cohort_n)

    if dq_exact.get("source") == "sample_fallback":
        created = pd.to_datetime(sample["created_date"])
        closed = pd.to_datetime(sample["closed_date"])
        dq_exact.update(
            {
                "closed_before_created": int(
                    ((sample["status"] == "Closed") & (closed < created)).sum()
                ),
                "closed_without_date": int(
                    ((sample["status"] == "Closed") & closed.isna()).sum()
                ),
                "not_closed_with_date": int(
                    ((sample["status"] != "Closed") & closed.notna()).sum()
                ),
                "closed_after_fetch": int((closed > pd.Timestamp(fetch_local)).sum()),
                "null_latitude": int(sample["latitude_r3"].isna().sum()),
                "null_zip": int(sample["incident_zip"].isna().sum()),
            }
        )

    # All assertions passed: write raw cache, provenance, then processed.
    raw_dir = root / "data" / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    file_by_name = {q["name"]: q["raw_file"] for q in queries}
    for name, frame in raw_frames.items():
        write_csv(frame, raw_dir / str(file_by_name[name]), float_format="%.6f")
    write_sample_gzip(sample, raw_dir / "nyc311_nov2026_sample.csv.gz")

    source = {
        "dataset": "311 Service Requests from 2020 to Present",
        "dataset_id": DATASET_ID,
        "endpoint": ENDPOINT,
        "attribution": ATTRIBUTION.format(date=fetch_local.strftime("%Y-%m-%d")),
        "cohort": {
            "label": "November 2026 cohort, status as of "
            + fetch_local.strftime("%Y-%m-%d"),
            "created_from": "2026-11-01T00:00:00",
            "created_before": "2026-12-01T00:00:00",
            "where": COHORT_WHERE,
        },
        "fetched_at_utc": fetch_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "fetched_at_america_new_york": fetch_local.strftime("%Y-%m-%dT%H:%M:%S"),
        "cohort_rows": cohort_n,
        "sample_rule": "unique_key::number % 20 = 0",
        "sample_rows": len(sample),
        "sample_share": round(len(sample) / cohort_n, 6),
        "queries": [
            {"name": q["name"], "raw_file": q["raw_file"], "params": q["params"]}
            for q in queries
        ],
        "fields_fetched": SAMPLE_FETCH_FIELDS,
        "sample_columns_committed": SAMPLE_COLUMNS,
        "fields_excluded_privacy": EXCLUDED_FIELDS,
        "coordinate_rounding_dp": 3,
        "synthetic": False,
        "licence_note": (
            "NYC Local Law 11 of 2012: public datasets available without "
            "registration, licence requirement or usage restrictions; "
            "metadata licence is null by design. Attribute the source."
        ),
        "known_drift_note": (
            "NYC corrects records over time; a re-fetch will not "
            "byte-match the committed cache. Provenance is this fetch "
            "timestamp, the queries and the row counts."
        ),
        "data_quality_exact": dq_exact,
        "raw_row_counts": {name: len(frame) for name, frame in raw_frames.items()},
    }
    (root / "data" / "data_source.json").write_text(
        json.dumps(source, indent=2, sort_keys=False) + "\n"
    )
    build_processed(root)
    return source


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--offline",
        action="store_true",
        help="rebuild processed CSVs from committed raw cache, no network",
    )
    args = parser.parse_args(argv)
    if args.offline:
        outputs = build_processed(ROOT)
        print(f"offline rebuild: {len(outputs)} processed CSVs written")
        return 0
    source = live_fetch(ROOT)
    print(
        f"live fetch: cohort={source['cohort_rows']} "
        f"sample={source['sample_rows']} "
        f"share={source['sample_share']:.4f} "
        f"fetched_at_utc={source['fetched_at_utc']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
