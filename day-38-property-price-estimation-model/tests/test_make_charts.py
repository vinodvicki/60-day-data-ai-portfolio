"""Chart generation smoke test (plan §6)."""

from __future__ import annotations

from pathlib import Path

from src import make_charts

EXPECTED = [
    "01_price_distribution_bands.png",
    "02_actual_vs_predicted_oof.png",
    "03_error_by_price_band.png",
    "04_residuals_vs_actual_price.png",
    "05_permutation_importance.png",
]


def test_charts_exist_and_nontrivial(root: Path) -> None:
    for name in EXPECTED:
        path = root / "outputs" / "charts" / name
        assert path.exists(), name
        assert path.stat().st_size > 20_000, name


def test_make_all_to_tmp(root: Path, tmp_path: Path) -> None:
    paths = make_charts.make_all(root / "data" / "processed", tmp_path)
    assert [p.name for p in paths] == EXPECTED
    assert all(p.stat().st_size > 20_000 for p in paths)
