"""Five chart files, non-trivial size, Pareto ends at 100%."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from src.make_charts import PROCESSED, make_all


def test_make_all_charts(tmp_path: Path) -> None:
    paths = make_all(PROCESSED, tmp_path)
    assert len(paths) == 5
    for path in paths:
        assert path.exists()
        assert path.stat().st_size > 10_000
    assert [p.name[:2] for p in paths] == ["01", "02", "03", "04", "05"]


def test_pareto_cumulative_ends_at_100() -> None:
    summary = pd.read_csv(PROCESSED / "class_summary.csv")
    assert summary["cumulative_share_pct"].iloc[-1] == pytest.approx(100.0)
    assert summary["share_among_faults_pct"].sum() == pytest.approx(100.0)
    assert summary["count"].is_monotonic_decreasing
