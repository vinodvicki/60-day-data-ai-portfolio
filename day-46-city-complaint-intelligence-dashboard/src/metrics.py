"""Pure metric functions for Day 46 (no I/O, no network).

Definitions are frozen in plan.md section 4: complaint-type
normalisation, valid-closed response times, closure-within-threshold
shares (30-day subset only), backlog age buckets, 0.01-degree grid
aggregation with suppression, and sample-vs-exact validation.
"""

from __future__ import annotations

import math
from datetime import datetime, timedelta

import numpy as np
import pandas as pd

BACKLOG_STATUSES = ("Open", "In Progress", "Assigned", "Pending", "Unspecified")
SUPPRESSION_MIN_N = 30
GRID_MIN_COUNT = 5
GRID_CELL_DEGREES = 0.01


def normalise_key(value: object) -> str:
    """Upper-case, trimmed grouping key for a complaint type/descriptor."""
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return ""
    return str(value).strip().upper()


def resolve_display_labels(raw_counts: pd.DataFrame) -> pd.DataFrame:
    """Map raw complaint variants to keys and display labels.

    ``raw_counts`` has columns ``complaint_type`` (raw) and ``n`` (exact
    count). Display label = raw variant with the highest exact count,
    ties broken alphabetically. Returns one row per raw variant with
    columns complaint_type_raw, complaint_key, display_label, n.
    """
    frame = raw_counts.copy()
    frame["complaint_type_raw"] = frame["complaint_type"].astype(str)
    frame["complaint_key"] = frame["complaint_type_raw"].map(normalise_key)
    frame = (
        frame.groupby(["complaint_type_raw", "complaint_key"], as_index=False)["n"]
        .sum()
        .sort_values(
            ["complaint_key", "n", "complaint_type_raw"],
            ascending=[True, False, True],
        )
        .reset_index(drop=True)
    )
    display = frame.drop_duplicates("complaint_key").set_index("complaint_key")[
        "complaint_type_raw"
    ]
    frame["display_label"] = frame["complaint_key"].map(display)
    return frame[["complaint_type_raw", "complaint_key", "display_label", "n"]]


def share(count: float, denominator: float) -> float:
    """count / denominator, 0.0 when the denominator is zero."""
    if denominator == 0:
        return 0.0
    return float(count) / float(denominator)


def classify_response(
    status: object,
    created: datetime | None,
    closed: datetime | None,
    fetch_local: datetime,
) -> str:
    """Classify one sampled record for response-time validity (plan S4).

    Returns one of: valid_closed, closed_before_created,
    closed_without_date, not_closed_with_date, closed_after_fetch,
    not_closed.
    """
    is_closed = str(status) == "Closed"
    if is_closed and closed is None:
        return "closed_without_date"
    if not is_closed and closed is not None:
        return "not_closed_with_date"
    if not is_closed:
        return "not_closed"
    assert created is not None and closed is not None
    if closed < created:
        return "closed_before_created"
    if closed > fetch_local:
        return "closed_after_fetch"
    return "valid_closed"


def duration_days(created: datetime, closed: datetime) -> float:
    """Elapsed days between two naive local timestamps."""
    return (closed - created).total_seconds() / 86400.0


def percentile(values: pd.Series, q: float) -> float:
    """Linear-interpolation percentile (pandas/NumPy default); NaN if empty."""
    clean = values.dropna()
    if clean.empty:
        return float("nan")
    return float(np.percentile(clean.to_numpy(dtype=float), q, method="linear"))


def response_summary(durations: pd.Series) -> dict[str, float]:
    """n / median / p90 / mean for valid-closed durations in days."""
    clean = durations.dropna()
    if clean.empty:
        return {
            "valid_closed_n": 0.0,
            "median_days": float("nan"),
            "p90_days": float("nan"),
            "mean_days": float("nan"),
        }
    return {
        "valid_closed_n": float(len(clean)),
        "median_days": float(clean.median()),
        "p90_days": percentile(clean, 90),
        "mean_days": float(clean.mean()),
    }


def closure_thresholds(
    durations: pd.Series,
    sampled_n: int,
    created: pd.Series,
    fetch_local: datetime,
    thresholds: tuple[int, ...] = (1, 3, 7, 14),
) -> dict[str, float]:
    """Closure-within-t-days shares over the full sampled group.

    Denominator is every sampled record in the group (open and invalid
    records count as not closed within t). The 30-day share uses only
    the subset created at or before fetch - 30 days, because late
    November is not fully observed for 30 days until 2026-12-30.
    ``durations`` holds valid-closed durations indexed like ``created``
    (NaN elsewhere).
    """
    result: dict[str, float] = {}
    for t in thresholds:
        within = int((durations <= t).sum())
        result[f"closed_within_{t}d_n"] = float(within)
        result[f"share_{t}d"] = share(within, sampled_n)
    cutoff = fetch_local - timedelta(days=30)
    subset_mask = created <= pd.Timestamp(cutoff)
    subset_n = int(subset_mask.sum())
    within_30 = int((durations[subset_mask] <= 30).sum())
    result["subset_30d_n"] = float(subset_n)
    result["closed_within_30d_n"] = float(within_30)
    result["share_30d_subset"] = share(within_30, subset_n)
    return result


def backlog_age_bucket(age_days: float) -> str:
    """Backlog age bucket anchored to the fetch lag (plan S4)."""
    if age_days <= 30:
        return "le30"
    if age_days <= 45:
        return "31_45"
    return "gt45"


def backlog_age_summary(ages: pd.Series) -> dict[str, float]:
    """Median/p90 age and bucket counts/shares for sampled backlog."""
    clean = ages.dropna()
    n = len(clean)
    buckets = clean.map(backlog_age_bucket) if n else pd.Series(dtype=str)
    result: dict[str, float] = {
        "sampled_backlog_n": float(n),
        "median_age_days": float(clean.median()) if n else float("nan"),
        "p90_age_days": percentile(clean, 90),
    }
    for bucket in ("le30", "31_45", "gt45"):
        count = int((buckets == bucket).sum()) if n else 0
        result[f"bucket_{bucket}_n"] = float(count)
        result[f"bucket_{bucket}_share"] = share(count, n)
    return result


def is_suppressed(n: int, minimum: int = SUPPRESSION_MIN_N) -> bool:
    """True when a sample-based group statistic must be suppressed (n<30)."""
    return n < minimum


def grid_cells(
    latitudes: pd.Series,
    longitudes: pd.Series,
    cell_degrees: float = GRID_CELL_DEGREES,
    min_count: int = GRID_MIN_COUNT,
) -> tuple[pd.DataFrame, int, int]:
    """Aggregate rounded coordinates to grid cells, suppressing small cells.

    Returns (cells, suppressed_cell_count, sampled_in_suppressed_cells).
    Cell coordinates are the cell's south-west corner, rounded to 2 dp.
    Null coordinates are excluded by the caller (count disclosed there).
    """
    frame = pd.DataFrame({"lat": latitudes, "lon": longitudes}).dropna()
    if frame.empty:
        empty = pd.DataFrame(columns=["lat_cell", "lon_cell", "sampled_n"])
        return empty, 0, 0
    frame["lat_cell"] = (np.floor(frame["lat"] / cell_degrees) * cell_degrees).round(2)
    frame["lon_cell"] = (np.floor(frame["lon"] / cell_degrees) * cell_degrees).round(2)
    cells = (
        frame.groupby(["lat_cell", "lon_cell"], as_index=False)
        .size()
        .rename(columns={"size": "sampled_n"})
        .sort_values(["lat_cell", "lon_cell"])
        .reset_index(drop=True)
    )
    suppressed = cells[cells["sampled_n"] < min_count]
    kept = cells[cells["sampled_n"] >= min_count].reset_index(drop=True)
    return kept, len(suppressed), int(suppressed["sampled_n"].sum())


def validation_rows(
    dimension: str,
    exact: pd.Series,
    sampled: pd.Series,
) -> pd.DataFrame:
    """Sample share vs exact share per group, difference in percentage points."""
    groups = sorted(set(exact.index) | set(sampled.index))
    exact_total = float(exact.sum())
    sample_total = float(sampled.sum())
    rows = []
    for group in groups:
        exact_n = float(exact.get(group, 0))
        sampled_n = float(sampled.get(group, 0))
        exact_share = share(exact_n, exact_total)
        sample_share = share(sampled_n, sample_total)
        diff_pp = (sample_share - exact_share) * 100.0
        rows.append(
            {
                "dimension": dimension,
                "group": group,
                "exact_n": int(exact_n),
                "exact_share": exact_share,
                "sampled_n": int(sampled_n),
                "sample_share": sample_share,
                "diff_pp": diff_pp,
                "abs_diff_pp": abs(diff_pp),
            }
        )
    return pd.DataFrame(rows)


def max_abs_diff_pp(validation: pd.DataFrame) -> float:
    """Maximum absolute sample-vs-exact share difference, in pp."""
    if validation.empty:
        return 0.0
    return float(validation["abs_diff_pp"].max())
