"""Day 34 smoke tests: shipped surfaces, honesty greps, data-size guard."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CHARTS = [
    "01_executive_kpi_trend.png",
    "02_cancellation_leakage.png",
    "03_channel_segment_mix.png",
    "04_weekday_profile.png",
    "05_forecast_benchmark.png",
]
ATTRIBUTION_FRAGMENT = "Antonio, N., de Almeida, A. & Nunes, L. (2019)"


def _surfaces() -> dict[str, str]:
    """Shipped text surfaces (plan/brief/checkpoints excluded)."""
    paths = [
        ROOT / "README.md",
        ROOT / "docs" / "kpi_definitions.md",
        ROOT / "docs" / "power_bi_measures.md",
        ROOT / "outputs" / "insights_summary.md",
        ROOT / "data" / "README.md",
        ROOT / "src" / "app.py",
        ROOT / "notebooks" / "analysis.ipynb",
    ]
    return {
        str(path.relative_to(ROOT)): path.read_text(encoding="utf-8") for path in paths
    }


def test_readme_embeds_all_charts_and_screenshot() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for chart in CHARTS:
        assert f"outputs/charts/{chart}" in readme
        assert (ROOT / "outputs" / "charts" / chart).exists()
    assert "screenshots/dashboard.png" in readme
    assert (ROOT / "screenshots" / "dashboard.png").exists()


def test_attribution_honesty_currency_grain_wording() -> None:
    surfaces = _surfaces()
    for name in ("README.md", "data/README.md", "src/app.py"):
        assert ATTRIBUTION_FRAGMENT in surfaces[name], name
    for name, text in surfaces.items():
        assert "currency units as recorded" in text, name
        assert "not observed" in text, name
    assert "night-date" in surfaces["README.md"].lower()
    assert "arrival-cohort" in surfaces["README.md"].lower()
    assert (
        "occupancy index (95th-percentile day = 100)" in surfaces["README.md"].lower()
    )


def test_honesty_grep_no_bare_occupancy_percent() -> None:
    for name, text in _surfaces().items():
        lowered = text.lower()
        assert "% occupancy" not in lowered, name
        assert "occupancy %" not in lowered, name
        for line in text.splitlines():
            if "RevPAR" in line:
                lowered_line = line.lower()
                assert any(
                    marker in lowered_line
                    for marker in (
                        "scenario",
                        "not observed",
                        "would require",
                        "true occupancy",
                        "labelled",
                        "assumption",
                        "assumes",
                        "not exactly",
                        "kpi definitions",
                        "occupancy and revpar",
                        "occupancy/revpar",
                    )
                ), f"{name}: unlabelled RevPAR line: {line}"


def test_causal_and_currency_grep() -> None:
    for name, text in _surfaces().items():
        lowered = text.lower()
        assert "caused" not in lowered, name
        assert "causes" not in lowered, name
        assert "drives cancellations" not in lowered, name
        assert "€" not in text, name
        assert "$" not in text, name


def test_kpi_definitions_and_power_bi_docs() -> None:
    kpi = (ROOT / "docs" / "kpi_definitions.md").read_text(encoding="utf-8")
    assert "95th-percentile" in kpi
    assert "183" in kpi and "224" in kpi
    assert "adr ≤ 0" in kpi
    assert "would require daily available-room" in kpi
    power_bi = (ROOT / "docs" / "power_bi_measures.md").read_text(encoding="utf-8")
    assert "Scenario Occupancy" in power_bi
    assert "Assumed Rooms" in power_bi
    assert "no .pbix" in power_bi
    assert "not run in Power BI" in power_bi


def test_no_secrets() -> None:
    pattern = re.compile(
        r"(api[_-]?key|secret|password|token)\s*[:=]\s*['\"][^'\"]{8,}['\"]",
        re.IGNORECASE,
    )
    for path in ROOT.rglob("*"):
        if not path.is_file() or ".venv" in path.parts:
            continue
        if "__pycache__" in path.parts or ".pytest_cache" in path.parts:
            continue
        if path.suffix.lower() not in {".py", ".md", ".txt", ".json", ".toml"}:
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        assert not pattern.search(text), str(path.relative_to(ROOT))


def test_data_size_guard_and_raw_absent() -> None:
    assert not (
        ROOT / "data" / "raw" / "hotels.csv"
    ).exists(), "raw hotels.csv must be deleted before validate (plan section 3.2)"
    total = 0
    for path in (ROOT / "data").rglob("*"):
        if path.is_file():
            size = path.stat().st_size
            assert size < 1_000_000, f"{path} is {size} bytes"
            total += size
    assert total < 5_000_000


def test_data_source_record_live() -> None:
    record = json.loads(
        (ROOT / "data" / "data_source.json").read_text(encoding="utf-8")
    )
    assert record["synthetic"] is False
    assert record["seed"] is None
    assert record["fallback_route"] == "live"
    assert record["rows"] == 119_390
    assert record["raw_bytes"] == 16_855_599
    assert len(record["slim_parts"]) == 3
    assert sum(part["rows"] for part in record["slim_parts"]) == 119_390
    assert record["occupancy_reference_daily"] == {
        "City Hotel": 224.0,
        "Resort Hotel": 183.0,
    }


def test_powerbi_fact_matches_daily_totals() -> None:
    daily = pd.read_csv(ROOT / "data" / "processed" / "daily_night_kpis.csv")
    fact = pd.read_csv(ROOT / "data" / "processed" / "powerbi_fact_daily.csv")
    assert int(fact["occupied_room_nights"].sum()) == int(
        daily["occupied_room_nights"].sum()
    )
    assert float(fact["revenue_proxy"].sum()) == float(daily["revenue_proxy"].sum())


def test_gitignore_exact_raw_path_only() -> None:
    lines = [
        line.strip()
        for line in (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    ]
    assert "data/raw/hotels.csv" in lines
    assert "data/raw/*_synthetic.json" in lines
    assert "data/" not in lines
    assert "data/raw/*" not in lines
