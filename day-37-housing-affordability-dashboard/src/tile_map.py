"""Day 37 — original tile-grid map of the 51 states (plan §5, §6).

One square tile per state (50 + DC) at fixed grid coordinates defined
here — no external GeoJSON, no network, deterministic. The same
drawing code renders chart 01 and the Streamlit Overview map, so the
static deliverable and the dashboard can never disagree. Tile position
is schematic (roughly geographic); tile area carries no meaning.
"""

from __future__ import annotations

from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import Normalize

# state abbreviation -> (row, col); row 0 is the top row.
TILE_GRID: dict[str, tuple[int, int]] = {
    "AK": (0, 0),
    "ME": (0, 11),
    "WA": (1, 0),
    "ID": (1, 1),
    "MT": (1, 2),
    "ND": (1, 3),
    "MN": (1, 4),
    "WI": (1, 5),
    "MI": (1, 6),
    "NY": (1, 9),
    "VT": (1, 10),
    "NH": (1, 11),
    "OR": (2, 0),
    "NV": (2, 1),
    "WY": (2, 2),
    "SD": (2, 3),
    "IA": (2, 4),
    "IL": (2, 5),
    "IN": (2, 6),
    "OH": (2, 7),
    "PA": (2, 8),
    "NJ": (2, 9),
    "CT": (2, 10),
    "MA": (2, 11),
    "CA": (3, 0),
    "UT": (3, 1),
    "CO": (3, 2),
    "NE": (3, 3),
    "MO": (3, 4),
    "KY": (3, 5),
    "WV": (3, 6),
    "VA": (3, 7),
    "MD": (3, 8),
    "DE": (3, 9),
    "RI": (3, 10),
    "AZ": (4, 1),
    "NM": (4, 2),
    "KS": (4, 3),
    "AR": (4, 4),
    "TN": (4, 5),
    "NC": (4, 6),
    "SC": (4, 7),
    "DC": (4, 8),
    "HI": (5, 0),
    "OK": (5, 3),
    "LA": (5, 4),
    "MS": (5, 5),
    "AL": (5, 6),
    "GA": (5, 7),
    "TX": (6, 3),
    "FL": (6, 7),
}


def draw_tile_panel(
    ax: Any,
    values: dict[str, float],
    title: str,
    value_format: str = "{:.1f}",
    cmap_name: str = "YlOrRd",
) -> Any:
    """Draw one labelled 51-tile panel on ``ax``; returns the mappable."""
    if set(values) != set(TILE_GRID):
        missing = sorted(set(TILE_GRID) - set(values))
        extra = sorted(set(values) - set(TILE_GRID))
        raise ValueError(f"tile values must cover 51 states; {missing=} {extra=}")
    cmap = plt.get_cmap(cmap_name)
    norm = Normalize(vmin=min(values.values()), vmax=max(values.values()))
    for abbr in sorted(TILE_GRID):
        row, col = TILE_GRID[abbr]
        value = values[abbr]
        face = cmap(norm(value))
        ax.add_patch(
            plt.Rectangle(
                (col, -row - 1),
                0.92,
                0.92,
                facecolor=face,
                edgecolor="white",
                linewidth=1.2,
            )
        )
        # Dark text on light tiles, white text on dark tiles.
        luminance = 0.299 * face[0] + 0.587 * face[1] + 0.114 * face[2]
        text_colour = "white" if luminance < 0.45 else "#1a202c"
        ax.text(
            col + 0.46,
            -row - 0.38,
            abbr,
            ha="center",
            va="center",
            fontsize=8,
            fontweight="bold",
            color=text_colour,
        )
        ax.text(
            col + 0.46,
            -row - 0.68,
            value_format.format(value),
            ha="center",
            va="center",
            fontsize=7,
            color=text_colour,
        )
    ax.set_xlim(-0.2, 12.1)
    ax.set_ylim(-7.2, 0.2)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(title, fontsize=12, fontweight="bold", pad=10)
    return plt.cm.ScalarMappable(norm=norm, cmap=cmap)


def two_panel_figure(
    left_values: dict[str, float],
    right_values: dict[str, float],
    left_title: str,
    right_title: str,
    left_format: str = "{:.1f}",
    right_format: str = "{:.1f}",
    left_label: str = "",
    right_label: str = "",
) -> Any:
    """Two side-by-side tile panels with colourbars (chart 01 / app)."""
    fig, axes = plt.subplots(1, 2, figsize=(15, 5.2))
    for ax, values, title, fmt, label in (
        (axes[0], left_values, left_title, left_format, left_label),
        (axes[1], right_values, right_title, right_format, right_label),
    ):
        mappable = draw_tile_panel(ax, values, title, value_format=fmt)
        bar = fig.colorbar(mappable, ax=ax, shrink=0.85, pad=0.02)
        bar.ax.tick_params(labelsize=8)
        if label:
            bar.set_label(label, fontsize=9)
    fig.tight_layout()
    return fig
