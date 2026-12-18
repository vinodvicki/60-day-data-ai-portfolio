"""Chart tests: exactly five valid, non-trivial PNGs."""

from __future__ import annotations

from pathlib import Path

from src.make_charts import make_all

ROOT = Path(__file__).resolve().parent.parent
EXPECTED = [
    "01_daily_generation_cf_proxy.png",
    "02_monthly_yield_by_city.png",
    "03_radiation_vs_generation_by_year.png",
    "04_holdout_actual_vs_predicted.png",
    "05_diurnal_profile_by_season.png",
]


def test_make_all_writes_exactly_five_pngs(tmp_path: Path) -> None:
    written = make_all(tmp_path)
    assert [path.name for path in written] == EXPECTED
    for path in written:
        data = path.read_bytes()
        assert data[:8] == b"\x89PNG\r\n\x1a\n"
        assert len(data) > 20_000


def test_committed_charts_exist() -> None:
    charts = sorted((ROOT / "outputs" / "charts").glob("*.png"))
    assert [path.name for path in charts] == EXPECTED
    for path in charts:
        assert path.stat().st_size < 1_000_000
