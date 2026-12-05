"""Day 28 — Taxi Demand Hotspot Prediction: hotspot definitions.

Pure functions; no I/O except through explicit arguments. The unit of
analysis is the zone-hour: one row per (``location_id``, floored
pickup hour) for zones 1-263 over the 720 hours of September 2026.

Hotspot rules (plan §0, brief §3 — both conditions are always
required, never either alone):

* H1 — a zone-hour is a hotspot when ``zscore >= 2.0`` **and**
  ``pickups >= 50``. The 50-pickup floor stops tiny zones from
  flagging on a single-trip spike.
* H3 — zones 264 (Unknown) and 265 (Outside of NYC) are excluded
  from ranking; functions here only ever see zones 1-263.

The z-score for zone z and hour h is ``(pickups(z, h) - mean_z) /
std_z`` where ``mean_z``/``std_z`` are taken over all 720 hours of
the month, zeros included — so callers must supply the full 263 x 720
grid (missing zone-hours filled with 0). Standard deviation is the
sample std (pandas default, ddof=1); a zero std yields a z-score of 0,
never NaN.
"""

from __future__ import annotations

import pandas as pd

N_HOURS = 720
HOTSPOT_ZSCORE_MIN = 2.0
HOTSPOT_PICKUPS_MIN = 50


def zone_stats(zone_hour: pd.DataFrame) -> pd.DataFrame:
    """Per-zone mean/std/max/total over the full 720-hour grid.

    ``zone_hour`` must be the full 263 x 720 grid (zeros included).
    Returns one row per zone with columns ``location_id``,
    ``mean_hourly_pickups``, ``std_hourly_pickups``,
    ``max_hourly_pickups``, ``total_pickups``.
    """
    if zone_hour.empty:
        raise ValueError("zone_hour is empty")
    grouped = zone_hour.groupby("location_id")["pickups"]
    stats = grouped.agg(["mean", "std", "max", "sum"]).reset_index()
    stats.columns = [
        "location_id",
        "mean_hourly_pickups",
        "std_hourly_pickups",
        "max_hourly_pickups",
        "total_pickups",
    ]
    stats["std_hourly_pickups"] = stats["std_hourly_pickups"].fillna(0.0)
    return stats


def zscore(pickups: pd.Series) -> pd.Series:
    """Per-zone z-score of a pickups series.

    ``pickups`` is indexed by ``(location_id, hour)`` (MultiIndex) —
    the mean/std are taken per ``location_id`` over the whole series.
    A plain (non-MultiIndex) series is treated as a single zone. A
    zone with std 0 gets z-score 0 for every hour, never NaN.
    """
    if pickups.empty:
        raise ValueError("pickups is empty")
    if isinstance(pickups.index, pd.MultiIndex):
        mean = pickups.groupby(level=0).transform("mean")
        std = pickups.groupby(level=0).transform("std")
    else:
        mean = pickups.mean()
        std = pickups.std()
    std = std.fillna(0.0) if hasattr(std, "fillna") else std
    safe_std = std.replace(0, pd.NA) if hasattr(std, "replace") else std
    result = (pickups - mean) / safe_std
    return result.fillna(0.0)


def flag_hotspots(zone_hour: pd.DataFrame) -> pd.DataFrame:
    """Add ``is_hotspot`` (1/0): z-score >= 2.0 AND pickups >= 50 (H1)."""
    if zone_hour.empty:
        raise ValueError("zone_hour is empty")
    if "zscore" not in zone_hour.columns:
        raise ValueError("zone_hour has no zscore column")
    flagged = zone_hour.copy()
    flagged["is_hotspot"] = (
        (flagged["zscore"] >= HOTSPOT_ZSCORE_MIN)
        & (flagged["pickups"] >= HOTSPOT_PICKUPS_MIN)
    ).astype(int)
    return flagged


def top_zones(summary: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    """Top-n zones by total pickups; stable sort, location_id tie-break."""
    if summary.empty:
        raise ValueError("summary is empty")
    ranked = summary.sort_values(
        ["total_pickups", "location_id"],
        ascending=[False, True],
        kind="stable",
    )
    return ranked.head(n).reset_index(drop=True)


def hotspot_summary(zone_hour: pd.DataFrame) -> pd.DataFrame:
    """The ``hotspot_summary.csv`` table: one row per ranked zone (263).

    ``zone_hour`` must be the full 263 x 720 grid carrying ``borough``,
    ``zone`` and ``zscore`` columns. Columns (exact order):
    ``location_id, borough, zone, total_pickups, mean_hourly_pickups,
    std_hourly_pickups, max_hourly_pickups, busiest_hour,
    hotspot_hours, hotspot_share_pct, rank_total``. ``hotspot_hours``
    counts hours with z-score >= 2.0 and pickups >= 50;
    ``hotspot_share_pct`` is ``hotspot_hours / 720 * 100``;
    ``busiest_hour`` is the ISO hour of the zone's max (first max on
    ties — the grid is hour-ordered); ``rank_total`` is 1 = most
    pickups overall. Sorted by ``rank_total``.
    """
    if zone_hour.empty:
        raise ValueError("zone_hour is empty")
    flagged = flag_hotspots(zone_hour)
    stats = zone_stats(flagged)
    stats = stats.set_index("location_id")
    hotspot_hours = flagged.groupby("location_id")["is_hotspot"].sum()
    meta = (
        flagged.drop_duplicates("location_id")[["location_id", "borough", "zone"]]
        .set_index("location_id")
        .sort_index()
    )
    # Busiest hour: first max in hour order (grid is sorted by hour).
    ordered = flagged.sort_values(["location_id", "hour"], kind="stable")
    idx_max = ordered.groupby("location_id")["pickups"].idxmax()
    busiest = ordered.loc[idx_max, ["location_id", "hour"]].set_index("location_id")
    rows: list[dict] = []
    for location_id in sorted(flagged["location_id"].unique()):
        lid = int(location_id)
        busiest_hour = busiest.loc[lid, "hour"]
        if isinstance(busiest_hour, pd.Timestamp):
            # Naive timestamps are TLC local time (America/New_York).
            busiest_hour = busiest_hour.tz_localize("America/New_York").isoformat()
        else:
            busiest_hour = str(busiest_hour)
        rows.append(
            {
                "location_id": lid,
                "borough": str(meta.loc[lid, "borough"]),
                "zone": str(meta.loc[lid, "zone"]),
                "total_pickups": int(stats.loc[lid, "total_pickups"]),
                "mean_hourly_pickups": round(
                    float(stats.loc[lid, "mean_hourly_pickups"]), 4
                ),
                "std_hourly_pickups": round(
                    float(stats.loc[lid, "std_hourly_pickups"]), 4
                ),
                "max_hourly_pickups": int(stats.loc[lid, "max_hourly_pickups"]),
                "busiest_hour": busiest_hour,
                "hotspot_hours": int(hotspot_hours.loc[lid]),
                "hotspot_share_pct": round(
                    float(hotspot_hours.loc[lid]) / N_HOURS * 100, 4
                ),
                "rank_total": 0,
            }
        )
    summary = pd.DataFrame(rows)
    summary = summary.sort_values(
        ["total_pickups", "location_id"], ascending=[False, True], kind="stable"
    ).reset_index(drop=True)
    summary["rank_total"] = range(1, len(summary) + 1)
    return summary[
        [
            "location_id",
            "borough",
            "zone",
            "total_pickups",
            "mean_hourly_pickups",
            "std_hourly_pickups",
            "max_hourly_pickups",
            "busiest_hour",
            "hotspot_hours",
            "hotspot_share_pct",
            "rank_total",
        ]
    ]
