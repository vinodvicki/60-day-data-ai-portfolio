"""Day 29 — hotspot flagging on grid-cell crash counts.

Pure functions only: no I/O except through explicit arguments. A cell
is a hotspot when its z-score is >= 2.0 AND it holds >= 5 crashes
(plan rule C1) — both conditions are required, never either alone.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

Z_THRESHOLD = 2.0
MIN_CRASHES = 5


def cell_zscores(cell_counts: pd.DataFrame) -> pd.DataFrame:
    """Add a ``zscore`` column (mean/std over populated cells).

    A zero standard deviation yields z-score 0, never NaN.
    """
    if cell_counts.empty:
        raise ValueError("cell_zscores: empty frame")
    counts = cell_counts["crashes"].to_numpy(dtype=float)
    mean = float(np.mean(counts))
    std = float(np.std(counts))
    result = cell_counts.copy()
    if std == 0.0:
        result["zscore"] = 0.0
    else:
        result["zscore"] = ((counts - mean) / std).round(3)
    return result


def flag_hotspots(cells: pd.DataFrame) -> pd.DataFrame:
    """Flag hotspot cells: z-score >= 2.0 AND crashes >= 5 (rule C1)."""
    if cells.empty:
        raise ValueError("flag_hotspots: empty frame")
    result = cells.copy()
    result["is_hotspot"] = (
        (result["zscore"] >= Z_THRESHOLD) & (result["crashes"] >= MIN_CRASHES)
    ).astype(int)
    return result


def top_cells(cells: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    """Top-n cells by crash count, stable sort with a cell tie-breaker."""
    if cells.empty:
        raise ValueError("top_cells: empty frame")
    ordered = cells.sort_values(
        ["crashes", "cell_lat", "cell_lon"],
        ascending=[False, True, True],
        kind="stable",
    )
    return ordered.head(n).reset_index(drop=True)


def top_street_in_cell(df: pd.DataFrame) -> str:
    """Most common ``on_street_name`` in a frame; "" when none recorded."""
    if df.empty:
        return ""
    streets = df["on_street_name"].dropna()
    streets = streets[streets.astype(str).str.strip() != ""]
    if streets.empty:
        return ""
    return str(streets.value_counts().index[0])
