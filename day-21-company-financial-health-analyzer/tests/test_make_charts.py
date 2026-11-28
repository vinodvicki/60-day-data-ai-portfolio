"""Day 21 — chart tests: the 4 PNGs exist, are valid PNGs, and regenerate
from the processed CSVs in a temp dir.
"""

from __future__ import annotations

import shutil
from pathlib import Path

from src.make_charts import make_all_charts

ROOT = Path(__file__).resolve().parents[1]
CHARTS = ROOT / "outputs" / "charts"
EXPECTED = [
    "01_revenue_growth.png",
    "02_margins.png",
    "03_leverage_liquidity.png",
    "04_zscore.png",
]
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


def test_charts_exist_and_are_png() -> None:
    for name in EXPECTED:
        path = CHARTS / name
        assert path.exists(), f"missing chart: {name}"
        assert path.stat().st_size > 10_000, f"chart suspiciously small: {name}"
        assert path.read_bytes()[:8] == PNG_MAGIC, f"not a PNG: {name}"


def test_charts_regenerate_from_processed_csvs(tmp_path: Path) -> None:
    day = tmp_path / "day"
    (day / "data" / "processed").mkdir(parents=True)
    for name in (
        "annual_facts.csv",
        "ratios.csv",
        "zscore.csv",
        "company_summary.csv",
        "macro_annual.csv",
    ):
        shutil.copy(
            ROOT / "data" / "processed" / name, day / "data" / "processed" / name
        )
    paths = make_all_charts(day)
    assert len(paths) == 4
    for path in paths:
        assert path.exists()
        assert path.read_bytes()[:8] == PNG_MAGIC
