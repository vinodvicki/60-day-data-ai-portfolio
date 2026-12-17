"""Chart generation: exactly five PNGs, regenerated deterministically."""

from __future__ import annotations

from pathlib import Path

from src.make_charts import main

ROOT = Path(__file__).resolve().parent.parent
CHARTS = ROOT / "outputs" / "charts"


def test_five_charts_exist_and_regenerate() -> None:
    paths = main()
    assert len(paths) == 5
    on_disk = sorted(CHARTS.glob("*.png"))
    assert [p.name for p in on_disk] == sorted(p.name for p in paths)
    for path in paths:
        assert path.stat().st_size > 10_000
        assert path.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
