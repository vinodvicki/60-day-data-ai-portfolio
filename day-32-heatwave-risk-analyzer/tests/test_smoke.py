"""Smoke tests — README embeds, provenance, attribution, no secrets."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

CHARTS = [
    "01_priority_map.png",
    "02_exposure_vs_vulnerability.png",
    "03_top20_priority.png",
    "04_summer_trend.png",
    "05_vulnerability_themes.png",
]

ATTRIBUTION_HEAT = (
    "NOAA National Centers for Environmental Information (NCEI), " "nClimDiv v1.0.0"
)
ATTRIBUTION_SVI = (
    "Centers for Disease Control and Prevention / Agency for Toxic "
    "Substances and Disease Registry / Geospatial Research, Analysis, "
    "and Services Program. CDC/ATSDR Social Vulnerability Index 2022 "
    "Database U.S."
)

SECRET_PATTERNS = [
    r"AKIA[0-9A-Z]{16}",  # AWS access key
    r"sk-[A-Za-z0-9]{20,}",  # OpenAI-style key
    r"ghp_[A-Za-z0-9]{20,}",  # GitHub personal access token
    r"github_pat_[A-Za-z0-9_]{20,}",
    r"api_key\s*=\s*['\"][^'\"]+['\"]",
    r"password\s*=\s*['\"][^'\"]+['\"]",
    r"-----BEGIN (?:RSA |EC |OPENSSH |PGP )?PRIVATE KEY-----",
]

EXCLUDED_DIRS = {".venv", "__pycache__", ".mypy_cache", ".ruff_cache", ".git"}
# Upstream handoff docs that *document* the secret patterns as literal text
# (plan.md section 5.8 lists them); they contain no actual secret values.
EXCLUDED_FILES = {"plan.md", "research_brief.md"}


def _day_files() -> list[Path]:
    files: list[Path] = []
    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        if path.name in EXCLUDED_FILES:
            continue
        if any(part in EXCLUDED_DIRS for part in path.parts):
            continue
        if path.suffix in {".png"}:
            continue  # binary images carry no secrets to scan
        files.append(path)
    return files


def test_readme_embeds_all_charts() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for chart in CHARTS:
        assert f"outputs/charts/{chart}" in readme, f"missing embed: {chart}"
        assert (ROOT / "outputs" / "charts" / chart).exists()


def test_readme_embeds_dashboard_screenshot() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "screenshots/dashboard.png" in readme
    assert (ROOT / "screenshots" / "dashboard.png").exists()
    assert (ROOT / "screenshots" / "dashboard.png").stat().st_size > 10_000


def test_readme_carries_attribution_conus_and_proxy_wording() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert ATTRIBUTION_HEAT in readme
    assert ATTRIBUTION_SVI in readme
    assert "CONUS" in readme
    assert "NOT a count of days" in readme


def test_dashboard_carries_attribution_conus_and_proxy_wording() -> None:
    # The attribution lines are built from concatenated literals in app.py,
    # so assert the distinctive substrings (the rendered dashboard shows
    # the full lines).
    app = (ROOT / "src" / "app.py").read_text(encoding="utf-8")
    assert "NOAA National Centers for Environmental Information (NCEI)" in app
    assert "nClimDiv v1.0.0" in app
    assert "Centers for Disease Control and Prevention" in app
    assert "CDC/ATSDR Social Vulnerability Index 2022" in app
    assert "CONUS" in app
    # Split across two concatenated literals in the source; both halves
    # are present and render as one sentence on the dashboard.
    assert "NOT a count of" in app
    assert "days ≥ 90" in app


def test_data_readme_documents_provenance() -> None:
    data_readme = (ROOT / "data" / "README.md").read_text(encoding="utf-8")
    for phrase in [
        "nClimDiv",
        "Social Vulnerability Index 2022",
        "1995–2024",
        "1961–1990",
        "3,098",
        "3,144",
        "data_source.json",
        "GHCN",
        "EPHT",
        "Census API",
    ]:
        assert phrase in data_readme, f"missing from data/README.md: {phrase}"


def test_data_source_json_has_required_fields() -> None:
    record = json.loads((ROOT / "data" / "data_source.json").read_text())
    for field in [
        "source",
        "procdate",
        "tmax_url",
        "svi_url",
        "geojson_url",
        "access_date",
        "window_recent",
        "window_baseline",
        "rows_parsed_tmax",
        "counties_heat",
        "rows_fetched_svi",
        "counties_joined",
        "dropped_non_conus",
        "unmatched_heat",
        "unmatched_svi",
        "normalisation_min_max",
        "hri_quintile_cut_points",
        "hot_months_max_observed",
        "synthetic",
        "seed",
        "attribution",
        "fetch",
    ]:
        assert field in record, f"missing data_source.json field: {field}"
    assert record["synthetic"] is False
    assert record["counties_joined"] == 3098
    assert record["dropped_non_conus"]["count"] == 35


def test_no_secrets_in_day_folder() -> None:
    offenders: list[str] = []
    for path in _day_files():
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for pattern in SECRET_PATTERNS:
            if re.search(pattern, text):
                offenders.append(f"{path.relative_to(ROOT)}: {pattern}")
    assert offenders == [], f"secret patterns found: {offenders}"


def test_processed_csvs_within_size_budget() -> None:
    processed = ROOT / "data" / "processed"
    total = sum(path.stat().st_size for path in processed.glob("*.csv"))
    assert total < 5_000_000, f"processed data {total} bytes exceeds 5 MB"
    assert (processed / "summer_tmax_annual.csv").stat().st_size < 2_000_000
    assert len(list(processed.glob("*.csv"))) == 7
