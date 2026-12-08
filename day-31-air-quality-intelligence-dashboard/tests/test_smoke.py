"""Smoke tests for Day 31: README embeds, attribution, no secrets."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

CHART_NAMES = [
    "01_site_ranking.png",
    "02_monthly_seasonal.png",
    "03_aqi_category_share.png",
    "04_site_map.png",
]
ATTRIBUTION_FRAGMENT = "Air Quality System Data Mart"
TWO_YEAR_LABEL = "2023–2024"

SECRET_PATTERNS = [
    re.compile(r"AKIA[0-9A-Z]{16}"),  # AWS access key id
    re.compile(r"sk-[A-Za-z0-9]{20,}"),  # OpenAI-style key
    re.compile(r"ghp_[A-Za-z0-9]{20,}"),  # GitHub classic PAT
    re.compile(r"github_pat_[A-Za-z0-9_]{20,}"),  # GitHub fine-grained PAT
    re.compile(r'api_key\s*=\s*["\'][^"\']+["\']'),
    re.compile(r'password\s*=\s*["\'][^"\']+["\']'),
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
]

EXCLUDED_DIRS = {
    ".venv",
    "__pycache__",
    ".git",
    ".mypy_cache",
    ".ruff_cache",
    ".pytest_cache",
    ".ipynb_checkpoints",
}
# Process documents quote the secret patterns verbatim (plan §5.10 lists
# them as the patterns to scan for), so they are false positives and are
# excluded; the scan covers the deliverable tree instead.
EXCLUDED_FILES = {"plan.md", "research_brief.md"}
EXCLUDED_PREFIXES = ("checkpoint-",)


def _text_files() -> list[Path]:
    files: list[Path] = []
    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        if any(part in EXCLUDED_DIRS for part in path.parts):
            continue
        if path.name in EXCLUDED_FILES or path.name.startswith(EXCLUDED_PREFIXES):
            continue
        if path.suffix.lower() in {".png", ".sqlite", ".db", ".ico"}:
            continue
        if path.name.endswith((".zip",)):
            continue  # raw EPA ZIP cache is data, not code/docs
        files.append(path)
    return files


def test_readme_embeds_all_charts_and_screenshot() -> None:
    """README Visuals section embeds all 4 charts + the dashboard screenshot."""
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "## Visuals" in readme
    for name in CHART_NAMES:
        assert f"outputs/charts/{name}" in readme, f"{name} not embedded in README"
        assert (ROOT / "outputs" / "charts" / name).exists(), f"{name} missing on disk"
    assert "screenshots/dashboard.png" in readme
    assert (ROOT / "screenshots" / "dashboard.png").exists()


def test_attribution_and_two_year_label() -> None:
    """Attribution line and two-year label appear in README + app."""
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert ATTRIBUTION_FRAGMENT in readme
    assert TWO_YEAR_LABEL in readme
    app = (ROOT / "src" / "app.py").read_text(encoding="utf-8")
    assert ATTRIBUTION_FRAGMENT in app
    assert "Two-year seasonal comparison" in app


def test_data_readme_documents_provenance() -> None:
    """data/README.md documents the source, window, sites and fetch record."""
    data_readme = (ROOT / "data" / "README.md").read_text(encoding="utf-8")
    assert "aqs.epa.gov" in data_readme
    assert "2023" in data_readme and "2024" in data_readme
    assert "Rubidoux" in data_readme  # Riverside substitution, recorded
    assert "data_source.json" in data_readme
    assert "San Bernardino" in data_readme


def test_no_secrets_in_day_folder() -> None:
    """No secret-like values anywhere in the day folder (code/docs/data)."""
    offenders: list[str] = []
    for path in _text_files():
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for pattern in SECRET_PATTERNS:
            if pattern.search(text):
                offenders.append(f"{path.relative_to(ROOT)}: {pattern.pattern}")
    assert not offenders, "possible secrets found:\n" + "\n".join(offenders)


def test_no_api_key_used_in_source() -> None:
    """No API key is used anywhere: the EPA feed is keyless."""
    for path in (ROOT / "src").rglob("*.py"):
        text = path.read_text(encoding="utf-8")
        assert "api_key" not in text.lower() or "no api key" in text.lower(), path
