"""Day 29 hotspot tests: z-scores, the C1 flag rule, top cells."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src import hotspot as hotspot_mod

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"


def test_zscore_matches_hand_computation(toy_cell_counts: pd.DataFrame) -> None:
    """Z-scores match hand-computed mean/std values."""
    scored = hotspot_mod.cell_zscores(toy_cell_counts)
    counts = toy_cell_counts["crashes"].to_numpy(dtype=float)
    mean = float(np.mean(counts))
    std = float(np.std(counts))
    expected = ((counts - mean) / std).round(3)
    assert np.allclose(scored["zscore"].to_numpy(), expected)
    assert scored.loc[scored["crashes"].idxmax(), "zscore"] > 2.0


def test_zscore_zero_std_is_zero_not_nan() -> None:
    """A zero standard deviation yields z-score 0, never NaN."""
    frame = pd.DataFrame(
        {
            "cell_lat": [40.75, 40.76, 40.77],
            "cell_lon": [-73.98, -73.98, -73.98],
            "crashes": [5, 5, 5],
        }
    )
    scored = hotspot_mod.cell_zscores(frame)
    assert (scored["zscore"] == 0.0).all()
    assert scored["zscore"].isna().sum() == 0


def test_hotspot_flag_needs_both_conditions() -> None:
    """Rule C1: z >= 2.0 AND crashes >= 5 — never either alone."""
    frame = pd.DataFrame(
        {
            "cell_lat": [40.75, 40.76, 40.77, 40.78],
            "cell_lon": [-73.98, -73.98, -73.98, -73.98],
            "crashes": [4, 500, 500, 5],
            "zscore": [2.5, 1.9, 2.5, 0.5],
        }
    )
    flagged = hotspot_mod.flag_hotspots(frame)
    assert flagged["is_hotspot"].tolist() == [0, 0, 1, 0]


def test_top_cells_by_count_with_stable_tie_breaker() -> None:
    """Top-n is by crash count, ties broken by cell lat/lon."""
    frame = pd.DataFrame(
        {
            "cell_lat": [40.76, 40.75, 40.77, 40.78],
            "cell_lon": [-73.98, -73.98, -73.98, -73.98],
            "crashes": [10, 10, 30, 5],
            "zscore": [1.0, 1.0, 3.0, 0.0],
            "is_hotspot": [0, 0, 1, 0],
        }
    )
    top = hotspot_mod.top_cells(frame, n=2)
    assert top["crashes"].tolist() == [30, 10]
    assert top.iloc[1]["cell_lat"] == 40.75


def test_top_street_in_cell_empty_when_none_recorded() -> None:
    """Empty string when no street is recorded in the cell."""
    frame = pd.DataFrame({"on_street_name": ["", None, "   "]})
    assert hotspot_mod.top_street_in_cell(frame) == ""
    assert hotspot_mod.top_street_in_cell(frame.iloc[0:0]) == ""


def test_hotspot_functions_raise_on_empty_frame() -> None:
    """Pure functions raise on a genuinely empty frame."""
    empty = pd.DataFrame({"cell_lat": [], "cell_lon": [], "crashes": []})
    with pytest.raises(ValueError):
        hotspot_mod.cell_zscores(empty)
    with pytest.raises(ValueError):
        hotspot_mod.flag_hotspots(empty)
    with pytest.raises(ValueError):
        hotspot_mod.top_cells(empty)


def test_hotspot_share_from_committed_cells() -> None:
    """Hotspot share = hotspot cells / populated cells (committed data)."""
    cells = pd.read_csv(PROCESSED / "hotspot_cells.csv")
    record = json.loads((ROOT / "data" / "data_source.json").read_text())
    n_hot = int(cells["is_hotspot"].sum())
    assert n_hot == record["hotspot_cells"]
    assert n_hot < len(cells)
    assert (cells.loc[cells["is_hotspot"] == 1, "crashes"] >= 5).all()
    assert (cells.loc[cells["is_hotspot"] == 1, "zscore"] >= 2.0).all()
    assert (cells.loc[cells["crashes"] < 5, "is_hotspot"] == 0).all()
