"""Five named charts build from processed CSVs (offline)."""

from __future__ import annotations

import math
import shutil
from pathlib import Path

from src import make_charts

EXPECTED: tuple[str, ...] = (
    "01_monthly_adr_index.png",
    "02_room_type_premium.png",
    "03_channel_parity_segment.png",
    "04_lead_time_curve.png",
    "05_adr_forecast.png",
)


def test_charts_build(root: Path, tmp_path: Path) -> None:
    processed = tmp_path / "data" / "processed"
    processed.mkdir(parents=True)
    for csv in (root / "data" / "processed").glob("*.csv"):
        shutil.copy(csv, processed / csv.name)
    paths = make_charts.make_all_charts(tmp_path)
    assert tuple(path.name for path in paths) == EXPECTED
    for path in paths:
        assert path.exists() and path.stat().st_size > 10_000
    # D-2: chart 04 n is eligible realised bookings (Resort 366+: 232 of 444
    # total bookings in lead_time_curve.csv), labelled as such in caption.
    assert make_charts.lead_time_n_label(232) == "n=232"
    # D-3: small-n Undefined crude parity (Resort 94.03, n=1) is not charted;
    # non-small-n parity is drawn unchanged. CSV rows are untouched.
    assert math.isnan(make_charts.charted_crude_parity(94.027318, small_n=True))
    assert make_charts.charted_crude_parity(79.470193, small_n=False) == 79.470193


def test_committed_charts_exist(root: Path) -> None:
    for name in EXPECTED:
        path = root / "outputs" / "charts" / name
        assert path.exists() and path.stat().st_size > 10_000
