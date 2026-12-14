"""Chart files exist, are non-trivial PNGs, and regenerate offline."""

from __future__ import annotations

from pathlib import Path

from src import make_charts

EXPECTED = [name for name, _ in make_charts.CHARTS]


def test_charts_exist(root: Path) -> None:
    assert len(EXPECTED) == 5
    for name in EXPECTED:
        path = root / "outputs" / "charts" / name
        assert path.exists(), name
        assert path.stat().st_size > 20_000, name
        assert path.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


def test_regenerate_all_charts(root: Path, tmp_path: Path) -> None:
    import shutil

    shutil.copytree(root / "data" / "processed", tmp_path / "data" / "processed")
    paths = make_charts.make_all(tmp_path)
    assert [p.name for p in paths] == EXPECTED
    assert all(p.stat().st_size > 20_000 for p in paths)
