"""Tile-grid map: exactly 51 tiles, unique coordinates (plan §8.4)."""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import pytest

from src import affordability_metrics as am
from src import tile_map


def test_51_tiles_unique_coordinates() -> None:
    assert len(tile_map.TILE_GRID) == 51
    assert len(set(tile_map.TILE_GRID.values())) == 51
    assert set(tile_map.TILE_GRID) == {abbr for abbr, _, _ in am.STATES}


def test_draw_panel_and_reject_incomplete(panel: pd.DataFrame) -> None:
    latest = panel[panel["year"] == 2025]
    values = dict(zip(latest["state_abbr"], latest["price_to_income"], strict=True))
    fig, ax = plt.subplots()
    tile_map.draw_tile_panel(ax, values, "test")
    plt.close(fig)
    incomplete = dict(values)
    incomplete.pop("CA")
    fig, ax = plt.subplots()
    with pytest.raises(ValueError, match="51 states"):
        tile_map.draw_tile_panel(ax, incomplete, "test")
    plt.close(fig)


def test_two_panel_figure(panel: pd.DataFrame) -> None:
    latest = panel[panel["year"] == 2025]
    pti = dict(zip(latest["state_abbr"], latest["price_to_income"], strict=True))
    rti = dict(zip(latest["state_abbr"], latest["rent_to_income_pct"], strict=True))
    fig = tile_map.two_panel_figure(pti, rti, "a", "b")
    assert len(fig.axes) >= 2
    plt.close(fig)
