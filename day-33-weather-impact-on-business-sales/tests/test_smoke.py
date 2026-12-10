"""Smoke tests — README embeds, provenance, attribution, no secrets,
causal-language rule."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

CHARTS = [
    "01_decision_chart.png",
    "02_anomaly_vs_sales.png",
    "03_lag_correlations.png",
    "04_time_series.png",
    "05_subsector_contrast.png",
]

ATTRIBUTION_WEATHER = (
    "NOAA National Centers for Environmental Information (NCEI), " "nClimDiv v1.0.0"
)
ATTRIBUTION_NATIONAL = (
    "U.S. Census Bureau, Advance Monthly Retail Trade Survey, "
    "via FRED (Federal Reserve Bank of St. Louis), series RSXFS"
)
ATTRIBUTION_CALIFORNIA = (
    "U.S. Census Bureau, Monthly State Retail Sales (experimental "
    "product), via FRED, series MSRSCATOTAL / MSRSCA445 / MSRSCA448"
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

EXCLUDED_DIRS = {
    ".venv",
    "__pycache__",
    ".mypy_cache",
    ".ruff_cache",
    ".pytest_cache",
    ".git",
}
# Upstream handoff docs (plan/brief/checkpoints) document the causal-language
# rule itself and quote the banned phrasing as an example; the grep below
# covers the deliverables the coder writes in stage 3.
EXCLUDED_FILES = {
    "plan.md",
    "research_brief.md",
    "checkpoint-stage1-researcher.md",
    "checkpoint-stage2-planner.md",
    "checkpoint-stage3-coder.md",
}

# The single approved negation sentence; every other occurrence of a
# banned causal phrase is a failure.
APPROVED_NEGATION = "this does not show that weather caused sales to move"

BANNED_CAUSAL = [
    "caused",
    "causes",
    "drives sales",
    "effect of weather on sales",
]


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


def _scanned_prose_files() -> list[Path]:
    """Deliverable prose/code files the causal-language rule covers."""
    candidates = [
        ROOT / "README.md",
        ROOT / "data" / "README.md",
        ROOT / "outputs" / "insights_summary.md",
        ROOT / "src" / "data_pipeline.py",
        ROOT / "src" / "make_charts.py",
        ROOT / "src" / "app.py",
        ROOT / "notebooks" / "analysis.ipynb",
    ]
    return [path for path in candidates if path.exists()]


def test_readme_exists() -> None:
    assert (ROOT / "README.md").read_text().strip() != ""


def test_data_readme_exists() -> None:
    assert (ROOT / "data" / "README.md").exists()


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


def test_readme_carries_attribution_and_caveats() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert ATTRIBUTION_WEATHER in readme
    assert ATTRIBUTION_NATIONAL in readme
    assert ATTRIBUTION_CALIFORNIA in readme
    assert "association, not causation" in readme.lower()
    assert "experimental" in readme
    assert "2020-01" in readme and "2021-12" in readme
    assert "never pooled" in readme.lower() or "not pooled" in readme.lower()
    assert "30" in readme  # coverage threshold, pinned verbatim


def test_dashboard_carries_attribution_and_caveats() -> None:
    app = (ROOT / "src" / "app.py").read_text(encoding="utf-8")
    assert "NOAA National Centers for Environmental Information (NCEI)" in app
    assert "nClimDiv v1.0.0" in app
    assert "Advance Monthly Retail Trade Survey" in app
    assert "Monthly State Retail Sales" in app
    assert "experimental" in app
    assert "Association, not causation" in app
    assert "never pooled" in app.lower() or "never combined" in app.lower()


def test_data_readme_documents_provenance() -> None:
    data_readme = (ROOT / "data" / "README.md").read_text(encoding="utf-8")
    for phrase in [
        "nClimDiv",
        "1992-01",
        "2026-10",
        "2019-01",
        "2026-08",
        "1991–2020",
        "dropped",
        "git-ignored",
        "offline",
        "MSRS",
        "RSXFS",
        "Census API",
        "EPA AirData",
        "data_source.json",
    ]:
        assert phrase in data_readme, f"missing from data/README.md: {phrase}"


def test_data_source_json_has_required_fields() -> None:
    record = json.loads((ROOT / "data" / "data_source.json").read_text())
    for field in [
        "source",
        "procdate",
        "tmax_url",
        "pcpn_url",
        "tmpc_url",
        "normals_tmax_url",
        "normals_pcpn_url",
        "fred_series",
        "access_date",
        "window_national",
        "window_california",
        "normals_reference",
        "rows_parsed_tmax",
        "rows_parsed_pcpn",
        "rows_fetched_fred",
        "months_joined_national",
        "months_joined_california",
        "months_dropped",
        "pandemic_window",
        "raw_file_sizes_bytes",
        "raw_data_decision",
        "synthetic",
        "seed",
        "fallback_route",
        "attribution",
        "fetch",
    ]:
        assert field in record, f"missing data_source.json field: {field}"
    assert record["synthetic"] is False
    assert record["seed"] is None
    assert record["fallback_route"] == "live"
    assert record["months_joined_national"] == 417
    assert record["months_joined_california"] == 92
    assert record["months_dropped"]["national"] == ["1992-01"]
    assert record["months_dropped"]["california"] == []


def test_no_causal_language_outside_approved_negation() -> None:
    offenders: list[str] = []
    for path in _scanned_prose_files():
        text = path.read_text(encoding="utf-8")
        # Normalise case + whitespace so markdown wrapping or a split
        # string literal cannot hide a banned phrase from the check.
        normalised = re.sub(r"\s+", " ", text.lower())
        cleaned = normalised.replace(APPROVED_NEGATION, "")
        for phrase in BANNED_CAUSAL:
            if phrase in cleaned:
                offenders.append(f"{path.relative_to(ROOT)}: {phrase!r}")
    assert offenders == [], f"banned causal phrasing found: {offenders}"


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
    assert (
        total < 1_000_000
    ), f"committed processed data {total} bytes exceeds the 1 MB budget"
    assert len(list(processed.glob("*.csv"))) == 8
    raw = ROOT / "data" / "raw"
    committed_raw = sum(path.stat().st_size for path in raw.glob("fred_*.csv"))
    assert committed_raw < 40_000


def test_gitignore_ignores_climdiv_cache_not_fred() -> None:
    gitignore = (ROOT / ".gitignore").read_text(encoding="utf-8")
    assert "data/raw/climdiv-*" in gitignore
    assert "data/raw/*_synthetic.json" in gitignore
    assert "data/raw/fred_" not in gitignore
    assert gitignore.strip().splitlines()[0].startswith("__pycache__")
