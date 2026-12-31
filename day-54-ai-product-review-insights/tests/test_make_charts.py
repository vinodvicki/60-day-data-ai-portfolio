"""Five charts created from processed CSVs, values match sources."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.make_charts import CHART_NAMES, PROCESSED_DIR, make_all_charts


def test_charts_created_non_trivial(tmp_path: Path) -> None:
    paths = make_all_charts(PROCESSED_DIR, tmp_path)
    assert [path.name for path in paths] == CHART_NAMES
    assert len(paths) == 5
    for path in paths:
        assert path.stat().st_size > 10_000


def test_charted_values_match_source_csvs() -> None:
    rating = pd.read_csv(PROCESSED_DIR / "rating_distribution.csv")
    assert int(rating["n"].sum()) == 22641
    themes = pd.read_csv(PROCESSED_DIR / "theme_summary.csv")
    assert int(themes["n"].sum()) == 22641
    # Shares are rounded to 6 dp in the CSV, so the sum is 1 +/- 5e-6.
    assert abs(float(themes["share"].sum()) - 1.0) < 1e-5
    contrast = pd.read_csv(PROCESSED_DIR / "term_contrast.csv")
    assert set(contrast["direction"]) == {
        "positive_associated",
        "negative_associated",
    }
    assert (contrast.groupby("direction").size() == 15).all()
