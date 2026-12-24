"""Day 47 pipeline: NYC DOHMH restaurant inspections (Socrata 43nn-pn8j).

Two layers from one endpoint (plan.md sections 2-4), window
2025-01-01 <= inspection_date < 2026-12-01, active establishments only:
- Layer A: exact SoQL aggregates over the full window (citation grain).
- Layer B: deterministic 10% CAMIS-cluster sample
  (``camis::number % 10 = 0``) for inspection-grain analysis, slim
  privacy allowlist; raw action text is mapped to ``action_category``
  in memory before any file write and is never committed in the sample.

Default run = live fetch (18 requests) + processed build.
``--offline`` rebuilds processed files from the committed raw cache
with no network, byte-identically, and never touches data_source.json.

This project describes inspection-system patterns in aggregate. It
does not rank individual restaurants by safety and publishes no
name/address-level output (name/address/phone/lat-long are never
fetched).
"""

from __future__ import annotations

import argparse
import gzip
import json
import os
import time
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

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

ENDPOINT = "https://data.cityofnewyork.us/resource/43nn-pn8j.json"
DATASET_ID = "43nn-pn8j"
DATASET_NAME = "DOHMH New York City Restaurant Inspection Results"
WINDOW_WHERE = (
    "inspection_date >= '2025-01-01T00:00:00' "
    "AND inspection_date < '2026-12-01T00:00:00'"
)
SAMPLE_WHERE = WINDOW_WHERE + " AND camis::number % 10 = 0"
ATTRIBUTION = (
    "Source: NYC Open Data, DOHMH New York City Restaurant Inspection "
    "Results (43nn-pn8j), accessed {date}; window/sampling/filtering "
    "described in data/README.md"
)
# Fields fetched for the row sample (allowlist, exhaustive). Raw
# ``action`` is mapped to ``action_category`` before any file write.
SAMPLE_FETCH_FIELDS = [
    "camis",
    "boro",
    "zipcode",
    "cuisine_description",
    "inspection_date",
    "inspection_type",
    "action",
    "violation_code",
    "critical_flag",
    "score",
    "grade",
    "grade_date",
]
SAMPLE_COLUMNS = [
    "camis",
    "boro",
    "zipcode",
    "cuisine_description",
    "inspection_date",
    "inspection_type",
    "action_category",
    "violation_code",
    "critical_flag",
    "score",
    "grade",
    "grade_date",
    "source_row",
]
EXCLUDED_FIELDS = [
    "dba",
    "building",
    "street",
    "phone",
    "latitude",
    "longitude",
    "location",
    "bin",
    "bbl",
    "nta",
    "census_tract",
    "community_board",
    "council_district",
    "record_date",
]
# Raw aggregate file schemas (name -> columns, in file order).
RAW_SCHEMAS: dict[str, list[str]] = {
    "monthly_counts": ["month", "citation_rows", "distinct_camis"],
    "borough_counts": ["boro", "citation_rows", "distinct_camis"],
    "borough_critical": ["boro", "critical_flag", "citation_rows"],
    "inspection_type_counts": [
        "inspection_type",
        "citation_rows",
        "score_present_rows",
        "grade_present_rows",
    ],
    "grade_row_counts": ["grade", "citation_rows"],
    "critical_flag_counts": ["critical_flag", "citation_rows"],
    "action_counts": ["action", "citation_rows"],
    "violation_code_counts": ["violation_code", "critical_flag", "citation_rows"],
    "violation_lookup": [
        "violation_code",
        "violation_description",
        "critical_flag",
        "citation_rows",
    ],
    "cuisine_counts": ["cuisine_description", "citation_rows", "distinct_camis"],
    "zip_counts": ["zipcode", "citation_rows", "distinct_camis"],
    "month_critical": ["month", "critical_flag", "citation_rows"],
    "month_inspection_type": ["month", "inspection_type", "citation_rows"],
}


def build_queries() -> list[dict[str, Any]]:
    """The 18 frozen Socrata query parameter sets (plan.md section 3)."""

    def group_query(
        name: str,
        select: str,
        group: str,
        order: str,
        raw_file: str,
        where: str = WINDOW_WHERE,
    ) -> dict[str, Any]:
        return {
            "name": name,
            "raw_file": raw_file,
            "params": {
                "$select": select,
                "$where": where,
                "$group": group,
                "$order": order,
                "$limit": "50000",
            },
        }

    month = "date_trunc_ym(inspection_date) as month"
    return [
        {
            "name": "window_count",
            "raw_file": None,
            "params": {
                "$select": (
                    "count(*) as citation_rows, "
                    "count(distinct camis) as distinct_camis"
                ),
                "$where": WINDOW_WHERE,
                "$limit": "50000",
            },
        },
        group_query(
            "monthly_counts",
            f"{month}, count(*) as citation_rows, "
            "count(distinct camis) as distinct_camis",
            "month",
            "month ASC",
            "monthly_counts.csv",
        ),
        group_query(
            "borough_counts",
            "boro, count(*) as citation_rows, "
            "count(distinct camis) as distinct_camis",
            "boro",
            "boro ASC",
            "borough_counts.csv",
        ),
        group_query(
            "borough_critical",
            "boro, critical_flag, count(*) as citation_rows",
            "boro, critical_flag",
            "boro ASC, critical_flag ASC",
            "borough_critical.csv",
        ),
        group_query(
            "inspection_type_counts",
            "inspection_type, count(*) as citation_rows, "
            "count(score) as score_present_rows, "
            "count(grade) as grade_present_rows",
            "inspection_type",
            "inspection_type ASC",
            "inspection_type_counts.csv",
        ),
        group_query(
            "grade_row_counts",
            "grade, count(*) as citation_rows",
            "grade",
            "grade ASC",
            "grade_row_counts.csv",
        ),
        group_query(
            "critical_flag_counts",
            "critical_flag, count(*) as citation_rows",
            "critical_flag",
            "critical_flag ASC",
            "critical_flag_counts.csv",
        ),
        group_query(
            "action_counts",
            "action, count(*) as citation_rows",
            "action",
            "action ASC",
            "action_counts.csv",
        ),
        group_query(
            "violation_code_counts",
            "violation_code, critical_flag, count(*) as citation_rows",
            "violation_code, critical_flag",
            "violation_code ASC, critical_flag ASC",
            "violation_code_counts.csv",
        ),
        group_query(
            "violation_lookup",
            "violation_code, violation_description, critical_flag, "
            "count(*) as citation_rows",
            "violation_code, violation_description, critical_flag",
            "violation_code ASC, violation_description ASC, critical_flag ASC",
            "violation_lookup.csv",
        ),
        group_query(
            "cuisine_counts",
            "cuisine_description, count(*) as citation_rows, "
            "count(distinct camis) as distinct_camis",
            "cuisine_description",
            "cuisine_description ASC",
            "cuisine_counts.csv",
        ),
        group_query(
            "zip_counts",
            "zipcode, count(*) as citation_rows, "
            "count(distinct camis) as distinct_camis",
            "zipcode",
            "zipcode ASC",
            "zip_counts.csv",
        ),
        group_query(
            "month_critical",
            f"{month}, critical_flag, count(*) as citation_rows",
            "month, critical_flag",
            "month ASC, critical_flag ASC",
            "month_critical.csv",
        ),
        group_query(
            "month_inspection_type",
            f"{month}, inspection_type, count(*) as citation_rows",
            "month, inspection_type",
            "month ASC, inspection_type ASC",
            "month_inspection_type.csv",
        ),
        {
            "name": "sentinel_count",
            "raw_file": None,
            "params": {
                "$select": "count(*) as sentinel_rows",
                "$where": "inspection_date = '1900-01-01T00:00:00'",
                "$limit": "50000",
            },
        },
        {
            "name": "record_date_max",
            "raw_file": None,
            "params": {
                "$select": "max(record_date) as record_date_max",
                "$limit": "50000",
            },
        },
        {
            "name": "sample_count",
            "raw_file": None,
            "params": {
                "$select": (
                    "count(*) as sample_rows, "
                    "count(distinct camis) as sample_distinct_camis"
                ),
                "$where": SAMPLE_WHERE,
                "$limit": "50000",
            },
        },
        {
            "name": "sample_rows",
            "raw_file": "nyc_restaurant_inspections_sample.csv.gz",
            "params": {
                "$select": ", ".join(SAMPLE_FETCH_FIELDS),
                "$where": SAMPLE_WHERE,
                "$order": (
                    "inspection_date ASC, camis ASC, "
                    "inspection_type ASC, violation_code ASC"
                ),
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
    headers = {"User-Agent": "day47-restaurant-inspection-analytics/1.0"}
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


def assert_group_sum(name: str, total: int, window_rows: int) -> None:
    """Fail loudly when a Layer A group-by does not sum to the window."""
    if total != window_rows:
        raise AssertionError(
            f"{name} sums to {total}, window row count is {window_rows}"
        )


def assert_sample(
    sample: pd.DataFrame,
    sample_count: int,
    sample_distinct: int,
    window_rows: int,
    window_distinct: int,
) -> None:
    """Sample assertions: count, shares, modulo, window, schema."""
    if len(sample) != sample_count:
        raise AssertionError(
            f"sample rows fetched {len(sample)} != sample count {sample_count}"
        )
    if int(sample["camis"].nunique()) != sample_distinct:
        raise AssertionError(
            f"sample distinct CAMIS {sample['camis'].nunique()} "
            f"!= sample count query {sample_distinct}"
        )
    row_share = len(sample) / window_rows if window_rows else 0.0
    est_share = sample_distinct / window_distinct if window_distinct else 0.0
    if not 0.09 <= row_share <= 0.11:
        raise AssertionError(f"sample row share {row_share:.4f} outside [9%, 11%]")
    if not 0.09 <= est_share <= 0.11:
        raise AssertionError(
            f"sample establishment share {est_share:.4f} outside [9%, 11%]"
        )
    if not bool((sample["camis"].astype(int) % 10 == 0).all()):
        raise AssertionError("sample row with camis % 10 != 0")
    dates = sample["inspection_date"].astype(str)
    if not bool(((dates >= "2025-01-01") & (dates < "2026-12-01")).all()):
        raise AssertionError("sample inspection_date outside the window")
    if list(sample["source_row"]) != list(range(len(sample))):
        raise AssertionError("source_row is not exactly 0..n-1 in fetch order")
    if list(sample.columns) != SAMPLE_COLUMNS:
        raise AssertionError(f"sample columns {list(sample.columns)} != allowlist")


def _date_only(value: Any) -> Any:
    """Naive calendar_date at midnight -> YYYY-MM-DD; null stays null."""
    if value is None:
        return None
    return str(value)[:10]


def sample_frame(rows: list[dict[str, Any]]) -> pd.DataFrame:
    """Slim sample frame; action mapped in memory, source_row assigned.

    ``source_row`` is the sequential index in fetch order, assigned
    before any filtering/mapping; rows are never re-sorted, so the
    committed file is in fetch order.
    """
    frame = records_frame(rows, SAMPLE_FETCH_FIELDS)
    frame["source_row"] = range(len(frame))
    frame["action_category"] = [metrics.action_category(v) for v in frame["action"]]
    frame = frame.drop(columns=["action"])
    frame["camis"] = frame["camis"].astype(str)
    frame["zipcode"] = [None if v is None else str(v) for v in frame["zipcode"]]
    frame["inspection_date"] = [_date_only(v) for v in frame["inspection_date"]]
    frame["grade_date"] = [_date_only(v) for v in frame["grade_date"]]
    frame["score"] = pd.to_numeric(frame["score"], errors="coerce")
    return frame[SAMPLE_COLUMNS].reset_index(drop=True)


def write_csv(frame: pd.DataFrame, path: Path, float_format: str = "%.6f") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(path, index=False, float_format=float_format, lineterminator="\n")


def write_gzip_csv(frame: pd.DataFrame, path: Path) -> None:
    """Deterministic gzip (mtime=0), floats at fixed 6 dp."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with (
        open(path, "wb") as raw_handle,
        gzip.GzipFile(filename="", mode="wb", fileobj=raw_handle, mtime=0) as gz,
    ):
        frame.to_csv(gz, index=False, float_format="%.6f", lineterminator="\n")


def read_raw_csv(path: Path) -> pd.DataFrame:
    """Read a committed raw aggregate; only the empty string means null."""
    return pd.read_csv(path, keep_default_na=False, dtype=str)


def read_sample(path: Path) -> pd.DataFrame:
    """Read the committed sample; camis/ZIP kept as text exactly."""
    frame = pd.read_csv(
        path,
        dtype={"camis": str, "zipcode": str, "boro": str},
        keep_default_na=False,
        na_values={
            "boro": [""],
            "zipcode": [""],
            "cuisine_description": [""],
            "inspection_type": [""],
            "violation_code": [""],
            "critical_flag": [""],
            "score": [""],
            "grade": [""],
            "grade_date": [""],
        },
    )
    frame["score"] = pd.to_numeric(frame["score"], errors="coerce")
    frame["source_row"] = frame["source_row"].astype(int)
    return frame


def _ints(frame: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    for column in columns:
        frame[column] = pd.to_numeric(frame[column], errors="coerce").fillna(0)
        frame[column] = frame[column].astype(int)
    return frame


def _modal(frame: pd.DataFrame, key: str, value: str) -> dict[str, str]:
    """Highest-count value per key (ties: alphabetical), from raw counts."""
    ordered = frame.sort_values(
        [key, "citation_rows", value],
        ascending=[True, False, True],
        kind="mergesort",
    )
    picked = ordered.drop_duplicates(key)
    return {
        str(k): str(v)
        for k, v in zip(picked[key], picked[value], strict=True)
        if str(k) != ""
    }


def build_processed(root: Path = ROOT) -> dict[str, pd.DataFrame]:
    """Build all 18 processed files from committed raw + data_source.json."""
    raw_dir = root / "data" / "raw"
    processed_dir = root / "data" / "processed"
    source = json.loads((root / "data" / "data_source.json").read_text())
    window_rows = int(source["window_rows"])
    window_distinct = int(source["window_distinct_camis"])

    raw: dict[str, pd.DataFrame] = {}
    for name in RAW_SCHEMAS:
        frame = read_raw_csv(raw_dir / f"{name}.csv")
        numeric = [c for c in frame.columns if c.endswith(("_rows", "_camis"))]
        raw[name] = _ints(frame, numeric)
    sample = read_sample(raw_dir / "nyc_restaurant_inspections_sample.csv.gz")
    inspections, conflicts = metrics.derive_inspections(sample)

    # ---- Monthly trend (exact + sample inspections) -------------------
    monthly = raw["monthly_counts"].copy()
    monthly["month"] = monthly["month"].astype(str).str.slice(0, 7)
    month_map = {
        str(r.month): (int(r.citation_rows), int(r.distinct_camis))
        for r in monthly.itertuples()
    }
    sample_month = (
        inspections.assign(
            month=inspections["inspection_date"].astype(str).str.slice(0, 7)
        )
        .groupby("month")
        .size()
        .to_dict()
    )
    trend = pd.DataFrame(
        {
            "month": metrics.MONTHS,
            "citation_rows": [month_map.get(m, (0, 0))[0] for m in metrics.MONTHS],
            "distinct_camis": [month_map.get(m, (0, 0))[1] for m in metrics.MONTHS],
            "sample_inspections": [int(sample_month.get(m, 0)) for m in metrics.MONTHS],
        }
    )
    trend["citations_per_camis"] = trend["citation_rows"] / trend[
        "distinct_camis"
    ].replace(0, pd.NA)
    trend["citations_per_camis"] = pd.to_numeric(
        trend["citations_per_camis"], errors="coerce"
    )
    trend["trailing_3m_mean_rows"] = (
        trend["citation_rows"].rolling(window=3, min_periods=1).mean()
    )
    monthly_trend = trend[
        [
            "month",
            "citation_rows",
            "distinct_camis",
            "citations_per_camis",
            "trailing_3m_mean_rows",
            "sample_inspections",
        ]
    ]

    # ---- Inspection-type summary (exact) ------------------------------
    type_summary = raw["inspection_type_counts"].copy()
    type_summary["inspection_type_label"] = [
        metrics.display_unknown(v) for v in type_summary["inspection_type"]
    ]
    type_summary["inspection_type_group"] = [
        metrics.inspection_type_group(v) for v in type_summary["inspection_type"]
    ]
    type_summary["share_of_window_rows"] = type_summary["citation_rows"] / window_rows
    type_summary["score_present_share"] = (
        type_summary["score_present_rows"] / type_summary["citation_rows"]
    )
    type_summary["grade_present_share"] = (
        type_summary["grade_present_rows"] / type_summary["citation_rows"]
    )
    type_summary = type_summary.sort_values(
        ["citation_rows", "inspection_type_label"],
        ascending=[False, True],
        kind="mergesort",
    ).reset_index(drop=True)
    inspection_type_summary = type_summary[
        [
            "inspection_type_label",
            "inspection_type_group",
            "citation_rows",
            "share_of_window_rows",
            "score_present_rows",
            "score_present_share",
            "grade_present_rows",
            "grade_present_share",
        ]
    ].rename(columns={"inspection_type_label": "inspection_type"})

    # ---- Sample inspection-grain distributions ------------------------
    grade_distribution = metrics.grade_distribution(inspections)
    score_distribution = metrics.score_distribution(inspections)
    monthly_grade_mix = metrics.monthly_grade_mix(inspections)

    # ---- Critical summary (both grains, never conflated) --------------
    critical_rows: list[dict[str, Any]] = []

    def exact_critical(
        slice_type: str, label: str, crit: int, not_crit: int, not_app: int
    ) -> None:
        denom = crit + not_crit
        critical_rows.append(
            {
                "grain": "citation_exact",
                "slice_type": slice_type,
                "slice": label,
                "critical_n": crit,
                "not_critical_n": not_crit,
                "not_applicable_n": not_app,
                "denominator": denom,
                "critical_share": crit / denom if denom else float("nan"),
            }
        )

    def flag_counts(frame: pd.DataFrame) -> tuple[int, int, int]:
        by_flag = {
            str(r.critical_flag): int(r.citation_rows) for r in frame.itertuples()
        }
        return (
            by_flag.get("Critical", 0),
            by_flag.get("Not Critical", 0),
            by_flag.get("Not Applicable", 0),
        )

    exact_critical("overall", "overall", *flag_counts(raw["critical_flag_counts"]))
    month_crit = raw["month_critical"].copy()
    month_crit["month"] = month_crit["month"].astype(str).str.slice(0, 7)
    for month in metrics.MONTHS:
        exact_critical(
            "month", month, *flag_counts(month_crit[month_crit["month"] == month])
        )
    boro_crit = raw["borough_critical"].copy()
    boro_crit["boro_label"] = [metrics.display_boro(v) for v in boro_crit["boro"]]
    for label in sorted(boro_crit["boro_label"].unique()):
        exact_critical(
            "borough",
            label,
            *flag_counts(boro_crit[boro_crit["boro_label"] == label]),
        )
    critical_rows.extend(metrics.critical_inspection_rows(inspections))
    critical_summary = pd.DataFrame(critical_rows)

    # ---- Violation summary (exact) ------------------------------------
    lookup = raw["violation_lookup"].copy()
    descriptions = _modal(lookup, "violation_code", "violation_description")
    code_counts = raw["violation_code_counts"].copy()
    modal_flag = _modal(code_counts, "violation_code", "critical_flag")
    violation_rows: list[dict[str, Any]] = []
    for code, group in code_counts.groupby("violation_code", sort=True):
        by_flag = {
            str(r.critical_flag): int(r.citation_rows) for r in group.itertuples()
        }
        total = int(group["citation_rows"].sum())
        code_label = metrics.display_unknown(code)
        violation_rows.append(
            {
                "violation_code": code_label,
                "violation_description": descriptions.get(str(code), ""),
                "citation_rows": total,
                "share_of_window_rows": total / window_rows,
                "critical_rows": by_flag.get("Critical", 0),
                "not_critical_rows": by_flag.get("Not Critical", 0),
                "not_applicable_rows": by_flag.get("Not Applicable", 0),
                "modal_critical_flag": modal_flag.get(str(code), ""),
            }
        )
    violation_summary = (
        pd.DataFrame(violation_rows)
        .sort_values(
            ["citation_rows", "violation_code"],
            ascending=[False, True],
            kind="mergesort",
        )
        .reset_index(drop=True)
    )
    violation_summary["rank"] = range(1, len(violation_summary) + 1)
    violation_summary = violation_summary[
        [
            "rank",
            "violation_code",
            "violation_description",
            "citation_rows",
            "share_of_window_rows",
            "critical_rows",
            "not_critical_rows",
            "not_applicable_rows",
            "modal_critical_flag",
        ]
    ]

    # ---- Repeats (sample) ---------------------------------------------
    repeat_summary, repeat_by_code = metrics.repeat_analysis(sample, inspections)
    exact_by_code = {
        str(r.violation_code): int(r.citation_rows)
        for r in violation_summary.itertuples()
    }
    desc_by_code = {
        str(r.violation_code): str(r.violation_description)
        for r in violation_summary.itertuples()
    }
    repeat_by_code["violation_description"] = [
        desc_by_code.get(str(c), "") for c in repeat_by_code["violation_code"]
    ]
    repeat_by_code["exact_citation_rows"] = [
        exact_by_code.get(str(c), 0) for c in repeat_by_code["violation_code"]
    ]
    repeat_by_code = repeat_by_code.sort_values(
        ["sample_establishments_with_code", "violation_code"],
        ascending=[False, True],
        kind="mergesort",
    ).reset_index(drop=True)
    repeat_by_code = repeat_by_code[
        [
            "violation_code",
            "violation_description",
            "exact_citation_rows",
            "sample_establishments_with_code",
            "sample_establishments_repeat",
            "repeat_rate",
            "se_floor",
            "suppression_flag",
        ]
    ]

    # ---- Re-inspection intervals + closures (sample) ------------------
    reinspection_intervals, interval_stats = metrics.reinspection_intervals(inspections)
    closures_summary = metrics.closures_summary(inspections)

    # ---- Borough / cuisine / ZIP --------------------------------------
    borough_exact = raw["borough_counts"].copy()
    borough_exact["boro_label"] = [
        metrics.display_boro(v) for v in borough_exact["boro"]
    ]
    borough_exact = (
        borough_exact.groupby("boro_label", as_index=False)[
            ["citation_rows", "distinct_camis"]
        ]
        .sum()
        .rename(columns={"boro_label": "boro"})
    )
    borough_sample = metrics.group_sample_metrics(
        inspections, "boro", metrics.display_boro
    ).rename(columns={"group": "boro"})
    borough_crit = critical_summary[
        (critical_summary["grain"] == "citation_exact")
        & (critical_summary["slice_type"] == "borough")
    ][["slice", "critical_n", "not_critical_n", "not_applicable_n", "critical_share"]]
    borough_summary = borough_exact.merge(
        borough_crit, left_on="boro", right_on="slice", how="left"
    ).drop(columns=["slice"])
    borough_summary = borough_summary.merge(borough_sample, on="boro", how="left")
    borough_summary["share_of_window_rows"] = (
        borough_summary["citation_rows"] / window_rows
    )
    borough_summary["citations_per_camis"] = (
        borough_summary["citation_rows"] / borough_summary["distinct_camis"]
    )
    borough_summary = borough_summary.sort_values(
        ["citation_rows", "boro"], ascending=[False, True], kind="mergesort"
    ).reset_index(drop=True)
    borough_columns = [
        "boro",
        "citation_rows",
        "share_of_window_rows",
        "distinct_camis",
        "citations_per_camis",
        "critical_n",
        "not_critical_n",
        "not_applicable_n",
        "critical_share",
        "sample_inspections",
        "sample_establishments",
        "cycle_initial_scored_n",
        "cycle_initial_median_score",
        "cycle_initial_median_suppressed",
        "cycle_reinspection_scored_n",
        "cycle_reinspection_median_score",
        "cycle_reinspection_median_suppressed",
        "graded_inspections",
        "grade_a_n",
        "a_share_of_graded",
        "pending_ungraded_n",
        "pending_ungraded_share",
    ]
    borough_summary = borough_summary[borough_columns]

    cuisine_exact = raw["cuisine_counts"].copy()
    cuisine_exact["cuisine_label"] = [
        metrics.display_unknown(v) for v in cuisine_exact["cuisine_description"]
    ]
    cuisine_exact = (
        cuisine_exact.groupby("cuisine_label", as_index=False)[
            ["citation_rows", "distinct_camis"]
        ]
        .sum()
        .rename(columns={"cuisine_label": "cuisine_description"})
        .sort_values(
            ["citation_rows", "cuisine_description"],
            ascending=[False, True],
            kind="mergesort",
        )
        .reset_index(drop=True)
    )
    top_cuisines = list(cuisine_exact.head(12)["cuisine_description"])
    cuisine_exact["display_group"] = [
        c if c in top_cuisines else "Other cuisines"
        for c in cuisine_exact["cuisine_description"]
    ]
    cuisine_sample = metrics.group_sample_metrics(
        inspections, "cuisine_description", metrics.display_unknown
    ).rename(columns={"group": "cuisine_description"})
    cuisine_summary = cuisine_exact.merge(
        cuisine_sample, on="cuisine_description", how="left"
    )
    cuisine_summary["share_of_window_rows"] = (
        cuisine_summary["citation_rows"] / window_rows
    )
    cuisine_summary["citations_per_camis"] = (
        cuisine_summary["citation_rows"] / cuisine_summary["distinct_camis"]
    )
    cuisine_summary = cuisine_summary[
        [
            "cuisine_description",
            "display_group",
            "citation_rows",
            "share_of_window_rows",
            "distinct_camis",
            "citations_per_camis",
        ]
        + borough_columns[9:]
    ]

    zip_exact = raw["zip_counts"].copy()
    zip_exact["zip_label"] = [metrics.display_unknown(v) for v in zip_exact["zipcode"]]
    zip_exact = (
        zip_exact.groupby("zip_label", as_index=False)[
            ["citation_rows", "distinct_camis"]
        ]
        .sum()
        .rename(columns={"zip_label": "zipcode"})
    )
    zip_exact["share_of_window_rows"] = zip_exact["citation_rows"] / window_rows
    zip_exact["citations_per_camis"] = (
        zip_exact["citation_rows"] / zip_exact["distinct_camis"]
    )
    known_zip = zip_exact[zip_exact["zipcode"] != "Unknown (null)"].sort_values(
        ["citation_rows", "zipcode"], ascending=[False, True], kind="mergesort"
    )
    known_zip = known_zip.assign(
        rank=pd.array(range(1, len(known_zip) + 1), dtype="Int64")
    )
    unknown_zip = zip_exact[zip_exact["zipcode"] == "Unknown (null)"].copy()
    unknown_zip["rank"] = pd.array([pd.NA] * len(unknown_zip), dtype="Int64")
    zip_summary = pd.concat([known_zip, unknown_zip], ignore_index=True)[
        [
            "rank",
            "zipcode",
            "citation_rows",
            "share_of_window_rows",
            "distinct_camis",
            "citations_per_camis",
        ]
    ]

    # ---- Action mapping ------------------------------------------------
    action_exact = raw["action_counts"].copy()
    action_exact["action_category"] = [
        metrics.action_category(v) for v in action_exact["action"]
    ]
    exact_by_category = (
        action_exact.groupby("action_category")["citation_rows"].sum().to_dict()
    )
    sample_insp_by_category = inspections.groupby("action_category").size().to_dict()
    mapping_rows: list[dict[str, Any]] = []
    for _prefix, category, rule in metrics.ACTION_RULES:
        mapping_rows.append(
            {
                "mapping_rule": rule,
                "action_category": category,
                "exact_citation_rows": int(exact_by_category.get(category, 0)),
                "sample_inspections": int(sample_insp_by_category.get(category, 0)),
            }
        )
    mapping_rows.append(
        {
            "mapping_rule": "anything else, including null action",
            "action_category": "other",
            "exact_citation_rows": int(exact_by_category.get("other", 0)),
            "sample_inspections": int(sample_insp_by_category.get("other", 0)),
        }
    )
    action_mapping = pd.DataFrame(mapping_rows)

    # ---- Sample-vs-exact validation ------------------------------------
    def counts_of(series: pd.Series) -> dict[str, int]:
        return {str(k): int(v) for k, v in Counter(series).items()}

    sample_boro = counts_of(
        pd.Series([metrics.display_boro(v) for v in sample["boro"]])
    )
    exact_boro = {str(r.boro): int(r.citation_rows) for r in borough_exact.itertuples()}
    sample_type = counts_of(
        pd.Series([metrics.display_unknown(v) for v in sample["inspection_type"]])
    )
    exact_type = {
        str(r.inspection_type): int(r.citation_rows)
        for r in inspection_type_summary.itertuples()
    }
    sample_flag = counts_of(
        pd.Series([metrics.display_unknown(v) for v in sample["critical_flag"]])
    )
    exact_flag = {
        metrics.display_unknown(r.critical_flag): int(r.citation_rows)
        for r in raw["critical_flag_counts"].itertuples()
    }
    top10_cuisines = list(cuisine_exact.head(10)["cuisine_description"])
    sample_cuisine_all = counts_of(
        pd.Series([metrics.display_unknown(v) for v in sample["cuisine_description"]])
    )
    exact_cuisine = {
        str(r.cuisine_description): int(r.citation_rows)
        for r in cuisine_exact.itertuples()
        if str(r.cuisine_description) in top10_cuisines
    }
    sample_cuisine = {c: sample_cuisine_all.get(c, 0) for c in top10_cuisines}
    validation = pd.DataFrame(
        metrics.validation_rows(
            "borough", exact_boro, sample_boro, window_rows, len(sample)
        )
        + metrics.validation_rows(
            "inspection_type", exact_type, sample_type, window_rows, len(sample)
        )
        + metrics.validation_rows(
            "critical_flag", exact_flag, sample_flag, window_rows, len(sample)
        )
        + metrics.validation_rows(
            "cuisine_top10", exact_cuisine, sample_cuisine, window_rows, len(sample)
        )
    )

    # ---- Data-quality panel ---------------------------------------------
    dq: list[dict[str, Any]] = []

    def dq_row(
        metric: str,
        value: int,
        denominator: int,
        grain: str,
        note: str,
    ) -> None:
        dq.append(
            {
                "metric": metric,
                "value": int(value),
                "denominator": int(denominator),
                "share": value / denominator if denominator else float("nan"),
                "grain": grain,
                "note": note,
            }
        )

    sentinel = int(source.get("sentinel_1900_rows") or 0)
    dq_row(
        "sentinel_1900_01_01_rows_whole_table",
        sentinel,
        sentinel,
        "exact_whole_table",
        "permit applicants never inspected; excluded by the window",
    )
    for record in inspection_type_summary.itertuples():
        dq_row(
            f"score_null_rows[{record.inspection_type}]",
            int(record.citation_rows - record.score_present_rows),
            int(record.citation_rows),
            "citation_exact",
            "score nulls are structural by inspection type, not missing at random",
        )
        dq_row(
            f"grade_null_rows[{record.inspection_type}]",
            int(record.citation_rows - record.grade_present_rows),
            int(record.citation_rows),
            "citation_exact",
            "grade-null includes scored >=14 initials awaiting re-inspection",
        )
    grade_rows_exact = {
        metrics.display_unknown(r.grade): int(r.citation_rows)
        for r in raw["grade_row_counts"].itertuples()
    }
    for grade in ("Z", "P", "N"):
        dq_row(
            f"grade_{grade}_citation_rows",
            grade_rows_exact.get(grade, 0),
            window_rows,
            "citation_exact",
            "citation-row grain, reconciliation only; not graded inspections",
        )
    overall_grades = grade_distribution[
        grade_distribution["inspection_type_group"] == "overall"
    ]
    for grade in ("Z", "P", "N", "null"):
        match = overall_grades[overall_grades["grade"] == grade]
        dq_row(
            f"grade_{grade}_sample_inspections",
            int(match["inspections"].iloc[0]) if len(match) else 0,
            len(inspections),
            "inspection_sample",
            "pending states are not grades; shown beside A/B/C everywhere",
        )
    dq_row(
        "grade_score_band_mismatch_inspections",
        metrics.grade_score_mismatches(inspections),
        int(
            overall_grades[overall_grades["grade"].isin(["A", "B", "C"])][
                "inspections"
            ].sum()
        ),
        "inspection_sample",
        "post-adjudication score updates; grade never corrected from score",
    )
    dup_groups, dup_extra = metrics.duplicate_stats(sample)
    dq_row(
        "duplicate_citation_groups",
        dup_groups,
        len(sample),
        "citation_sample",
        "same camis/date/type/code cited >1 in one inspection; kept as published",
    )
    dq_row(
        "duplicate_extra_rows",
        dup_extra,
        len(sample),
        "citation_sample",
        "rows beyond the first in duplicate groups; repeat logic uses "
        "distinct inspections so duplicates cannot create a repeat",
    )
    for field in metrics.CONFLICT_FIELDS:
        dq_row(
            f"field_conflict_inspections[{field}]",
            int(conflicts[field]),
            len(inspections),
            "inspection_sample",
            "inspections with >1 distinct non-null value; most frequent "
            "value kept, ties broken by smallest value",
        )
    dq_row(
        "inspections_with_any_field_conflict",
        int(inspections["has_field_conflict"].sum()),
        len(inspections),
        "inspection_sample",
        "has_field_conflict flag on inspections_sample.csv.gz",
    )
    boro_zero_exact = int(
        raw["borough_counts"]
        .loc[raw["borough_counts"]["boro"] == "0", "citation_rows"]
        .sum()
    )
    dq_row(
        "boro_coded_0_citation_rows",
        boro_zero_exact,
        window_rows,
        "citation_exact",
        "kept as its own category 'Unknown (coded 0)', never remapped",
    )
    dq_row(
        "boro_coded_0_sample_rows",
        int((sample["boro"] == "0").sum()),
        len(sample),
        "citation_sample",
        "sample counterpart of the exact boro='0' count",
    )
    code_null_exact = int(
        code_counts.loc[code_counts["violation_code"] == "", "citation_rows"].sum()
    )
    na_exact = int(
        raw["critical_flag_counts"]
        .loc[
            raw["critical_flag_counts"]["critical_flag"] == "Not Applicable",
            "citation_rows",
        ]
        .sum()
    )
    dq_row(
        "violation_code_null_citation_rows",
        code_null_exact,
        window_rows,
        "citation_exact",
        "no-violation inspections are normally a single code-null row",
    )
    dq_row(
        "not_applicable_citation_rows",
        na_exact,
        window_rows,
        "citation_exact",
        "excluded from the critical-share denominator, counted beside it",
    )
    sample_code_null = sample["violation_code"].isna()
    sample_na = sample["critical_flag"] == "Not Applicable"
    dq_row(
        "sample_code_null_and_not_applicable_rows",
        int((sample_code_null & sample_na).sum()),
        len(sample),
        "citation_sample",
        "cross-tab cell; code-null and Not Applicable are not assumed 1:1",
    )
    dq_row(
        "sample_code_null_not_not_applicable_rows",
        int((sample_code_null & ~sample_na).sum()),
        len(sample),
        "citation_sample",
        "cross-tab cell; code-null rows carrying another critical flag",
    )
    dq_row(
        "sample_not_applicable_with_code_rows",
        int((~sample_code_null & sample_na).sum()),
        len(sample),
        "citation_sample",
        "cross-tab cell; coded rows flagged Not Applicable",
    )
    coded_and_null = int(
        (
            inspections["n_citation_rows"].gt(0)
            & inspections["camis"].isin(sample.loc[sample_code_null, "camis"])
        ).sum()
    )
    # Precise count: inspections containing both a code-null and coded row.
    null_keys = set(
        zip(
            sample.loc[sample_code_null, "camis"],
            sample.loc[sample_code_null, "inspection_date"],
            sample.loc[sample_code_null, "inspection_type"].fillna(""),
            strict=True,
        )
    )
    coded_keys = set(
        zip(
            sample.loc[~sample_code_null, "camis"],
            sample.loc[~sample_code_null, "inspection_date"],
            sample.loc[~sample_code_null, "inspection_type"].fillna(""),
            strict=True,
        )
    )
    coded_and_null = len(null_keys & coded_keys)
    dq_row(
        "inspections_with_code_null_and_coded_rows",
        coded_and_null,
        len(inspections),
        "inspection_sample",
        "code-null row coexisting with coded rows in one inspection",
    )
    boro_per_camis = sample.groupby("camis")["boro"].nunique(dropna=True)
    dq_row(
        "sample_camis_under_multiple_boroughs",
        int((boro_per_camis > 1).sum()),
        int(sample["camis"].nunique()),
        "establishment_sample",
        "a CAMIS can appear under >1 borough value over time",
    )
    borough_distinct_sum = int(borough_exact["distinct_camis"].sum())
    dq_row(
        "borough_distinct_camis_sum_excess_over_window",
        borough_distinct_sum - window_distinct,
        window_distinct,
        "establishment_exact",
        "group distinct-CAMIS counts overlap; never forced to partition",
    )
    # Code -> flag/description consistency from the lookup table.
    lookup_coded = lookup[lookup["violation_code"] != ""]
    multi_flag = int(
        (lookup_coded.groupby("violation_code")["critical_flag"].nunique() > 1).sum()
    )
    multi_desc = int(
        (
            lookup_coded.groupby("violation_code")["violation_description"].nunique()
            > 1
        ).sum()
    )
    dq_row(
        "violation_codes_with_multiple_critical_flags",
        multi_flag,
        int(lookup_coded["violation_code"].nunique()),
        "citation_exact",
        "modal flag shown in violation_summary; exceptions kept, not assumed away",
    )
    dq_row(
        "violation_codes_with_multiple_descriptions",
        multi_desc,
        int(lookup_coded["violation_code"].nunique()),
        "citation_exact",
        "modal description shown; all lookup rows kept in raw",
    )
    null_action_exact = int(
        raw["action_counts"]
        .loc[raw["action_counts"]["action"] == "", "citation_rows"]
        .sum()
    )
    dq_row(
        "null_action_citation_rows",
        null_action_exact,
        window_rows,
        "citation_exact",
        "mapped to action_category 'other'",
    )
    dq_row(
        "null_cuisine_citation_rows",
        int(
            raw["cuisine_counts"]
            .loc[raw["cuisine_counts"]["cuisine_description"] == "", "citation_rows"]
            .sum()
        ),
        window_rows,
        "citation_exact",
        "shown as 'Unknown (null)'; cuisine is owner-provided and noisy",
    )
    dq_row(
        "null_zip_citation_rows",
        int(
            raw["zip_counts"]
            .loc[raw["zip_counts"]["zipcode"] == "", "citation_rows"]
            .sum()
        ),
        window_rows,
        "citation_exact",
        "shown as 'Unknown (null)', excluded from ZIP ranking",
    )
    dq_row(
        "null_boro_citation_rows",
        int(
            raw["borough_counts"]
            .loc[raw["borough_counts"]["boro"] == "", "citation_rows"]
            .sum()
        ),
        window_rows,
        "citation_exact",
        "shown as 'Unknown (null)'",
    )
    dq_row(
        "sample_rows_score_over_100",
        int((sample["score"] > 100).sum()),
        len(sample),
        "citation_sample",
        "exact count not queried; labelled sample. No mean-score headline",
    )
    dq_row(
        "sample_inspections_negative_score",
        int((pd.to_numeric(inspections["score"], errors="coerce") < 0).sum()),
        len(inspections),
        "inspection_sample",
        "excluded from score-band denominators if present",
    )
    dq_row(
        "same_day_initial_reinspection_pairs",
        int(interval_stats["same_day_initial_reinspection"]),
        int(interval_stats["poor_initial_total"]),
        "inspection_sample",
        "same-day re-inspections are not paired (strictly-after rule)",
    )
    dq_row(
        "unexpected_grade_sample_inspections",
        metrics.unexpected_grades(inspections),
        len(inspections),
        "inspection_sample",
        "grades outside A/B/C/Z/P/N/null kept as their own row",
    )
    dq_row(
        "sample_validation_max_abs_diff_pp_x1000",
        round(metrics.max_abs_diff_pp(validation) * 1000),
        len(sample),
        "citation_sample",
        "max |sample share - exact share| in pp, multiplied by 1000",
    )
    data_quality = pd.DataFrame(dq)

    outputs: dict[str, pd.DataFrame] = {
        "monthly_trend.csv": monthly_trend,
        "inspection_type_summary.csv": inspection_type_summary,
        "grade_distribution.csv": grade_distribution,
        "score_distribution.csv": score_distribution,
        "monthly_grade_mix.csv": monthly_grade_mix,
        "critical_summary.csv": critical_summary,
        "violation_summary.csv": violation_summary,
        "repeat_summary.csv": repeat_summary,
        "repeat_by_code.csv": repeat_by_code,
        "reinspection_intervals.csv": reinspection_intervals,
        "borough_summary.csv": borough_summary,
        "cuisine_summary.csv": cuisine_summary,
        "zip_summary.csv": zip_summary,
        "closures_summary.csv": closures_summary,
        "sample_validation.csv": validation,
        "data_quality.csv": data_quality,
        "action_mapping.csv": action_mapping,
    }
    processed_dir.mkdir(parents=True, exist_ok=True)
    for filename, frame in outputs.items():
        write_csv(frame, processed_dir / filename)
    write_gzip_csv(inspections, processed_dir / "inspections_sample.csv.gz")
    outputs["inspections_sample.csv.gz"] = inspections
    return outputs


def _aggregate_frame(rows: list[dict[str, Any]], fields: list[str]) -> pd.DataFrame:
    frame = records_frame(rows, fields)
    for column in fields:
        if column.endswith(("_rows", "_camis")):
            frame[column] = pd.to_numeric(frame[column], errors="coerce").fillna(0)
            frame[column] = frame[column].astype(int)
        elif column == "month":
            frame[column] = [_date_only(v)[:7] if v else v for v in frame[column]]
    return frame


def live_fetch(root: Path = ROOT) -> dict[str, Any]:
    """Run the 18 live requests, assert, then write raw + processed."""
    fetch_utc = datetime.now(UTC)
    queries = build_queries()
    by_name = {q["name"]: q for q in queries}
    session = requests.Session()

    def get(name: str) -> list[dict[str, Any]]:
        return fetch_json(by_name[name]["params"], session=session)

    window = get("window_count")[0]
    window_rows = int(window["citation_rows"])
    window_distinct = int(window["distinct_camis"])

    raw_frames: dict[str, pd.DataFrame] = {}
    for name, fields in RAW_SCHEMAS.items():
        frame = _aggregate_frame(get(name), fields)
        assert_group_sum(name, int(frame["citation_rows"].sum()), window_rows)
        raw_frames[name] = frame

    borough_distinct_sum = int(raw_frames["borough_counts"]["distinct_camis"].sum())
    if borough_distinct_sum < window_distinct:
        raise AssertionError(
            f"borough distinct sum {borough_distinct_sum} < window "
            f"distinct {window_distinct}"
        )

    # Provenance queries (plan section 9.6 fallback: null + note, no
    # invented values, no new query shapes).
    sentinel_rows: int | None
    record_date_max: str | None
    provenance_notes: list[str] = []
    try:
        sentinel_rows = int(get("sentinel_count")[0]["sentinel_rows"])
    except (RuntimeError, KeyError, TypeError, ValueError) as exc:
        sentinel_rows = None
        provenance_notes.append(f"sentinel_count query failed: {exc}")
    try:
        record_date_max = _date_only(get("record_date_max")[0]["record_date_max"])
    except (RuntimeError, KeyError, TypeError, ValueError) as exc:
        record_date_max = None
        provenance_notes.append(f"record_date_max query failed: {exc}")

    sample_count_row = get("sample_count")[0]
    sample_count = int(sample_count_row["sample_rows"])
    sample_distinct = int(sample_count_row["sample_distinct_camis"])
    sample = sample_frame(get("sample_rows"))
    assert_sample(sample, sample_count, sample_distinct, window_rows, window_distinct)

    # All assertions passed: write raw cache, provenance, then processed.
    raw_dir = root / "data" / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    for name, frame in raw_frames.items():
        write_csv(frame, raw_dir / f"{name}.csv")
    write_gzip_csv(sample, raw_dir / "nyc_restaurant_inspections_sample.csv.gz")

    fetch_date = fetch_utc.strftime("%Y-%m-%d")
    source: dict[str, Any] = {
        "dataset": DATASET_NAME,
        "dataset_id": DATASET_ID,
        "endpoint": ENDPOINT,
        "attribution": ATTRIBUTION.format(date=fetch_date),
        "window": {
            "label": (
                "inspections dated Jan 2025-Nov 2026, extract as of "
                f"{fetch_date}, active establishments only"
            ),
            "inspection_date_from": "2025-01-01T00:00:00",
            "inspection_date_before": "2026-12-01T00:00:00",
            "where": WINDOW_WHERE,
        },
        "fetched_at_utc": fetch_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "record_date_max": record_date_max,
        "sentinel_1900_rows": sentinel_rows,
        "window_rows": window_rows,
        "window_distinct_camis": window_distinct,
        "sample_rule": "camis::number % 10 = 0",
        "sample_rows": len(sample),
        "sample_distinct_camis": sample_distinct,
        "sample_row_share": round(len(sample) / window_rows, 6),
        "sample_establishment_share": round(sample_distinct / window_distinct, 6),
        "queries": [
            {"name": q["name"], "raw_file": q["raw_file"], "params": q["params"]}
            for q in queries
        ],
        "fields_fetched": SAMPLE_FETCH_FIELDS,
        "fields_committed": SAMPLE_COLUMNS,
        "fields_excluded_privacy": EXCLUDED_FIELDS,
        "synthetic": False,
        "licence_note": (
            "NYC Local Law 11 of 2012: public datasets available without "
            "registration, licence requirement or usage restrictions; "
            "metadata licence is null by design. Attribute the source "
            "and describe window/sampling/filtering (data/README.md)."
        ),
        "known_drift_note": (
            "Scores are updated after adjudication and the extract "
            "updates daily; a re-fetch will not byte-match the committed "
            "cache. Provenance is this fetch timestamp, the queries and "
            "the row counts; --offline reproduces every processed "
            "figure from the cache."
        ),
        "provenance_notes": provenance_notes,
        "raw_row_counts": {name: len(f) for name, f in raw_frames.items()},
    }
    (root / "data" / "data_source.json").write_text(
        json.dumps(source, indent=2, sort_keys=True) + "\n"
    )
    build_processed(root)
    return source


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--offline",
        action="store_true",
        help="rebuild processed files from committed raw cache, no network",
    )
    args = parser.parse_args(argv)
    if args.offline:
        outputs = build_processed(ROOT)
        print(f"offline rebuild: {len(outputs)} processed files written")
        return 0
    source = live_fetch(ROOT)
    print(
        f"live fetch: window_rows={source['window_rows']} "
        f"window_distinct_camis={source['window_distinct_camis']} "
        f"sample_rows={source['sample_rows']} "
        f"sample_distinct_camis={source['sample_distinct_camis']} "
        f"row_share={source['sample_row_share']:.4f} "
        f"fetched_at_utc={source['fetched_at_utc']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
