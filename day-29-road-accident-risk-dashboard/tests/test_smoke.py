"""Day 29 smoke tests: README embeds the charts + preview, no secrets."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

CHART_FILES = [
    "01_hotspot_map.png",
    "02_hourly_profile.png",
    "03_monthly_trend.png",
    "04_contributing_factors.png",
    "05_top_streets.png",
]

SECRET_PATTERNS = [
    r"AKIA[0-9A-Z]{16}",
    r"sk-[A-Za-z0-9]{20,}",
    r"ghp_[A-Za-z0-9]{20,}",
    r"github_pat_[A-Za-z0-9_]{20,}",
    r"api[_-]?key\s*=\s*['\"][^'\"]+['\"]",
    r"password\s*=\s*['\"][^'\"]+['\"]",
    r"-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----",
]


def test_readme_embeds_all_five_charts() -> None:
    """README Visuals section embeds the 5 chart images."""
    readme = (ROOT / "README.md").read_text()
    for name in CHART_FILES:
        assert f"outputs/charts/{name}" in readme, name
        assert (ROOT / "outputs" / "charts" / name).exists(), name


def test_readme_embeds_dashboard_preview_and_attribution() -> None:
    """README embeds the dashboard screenshot and the attribution line."""
    readme = (ROOT / "README.md").read_text()
    assert "screenshots/dashboard.png" in readme
    assert (ROOT / "screenshots" / "dashboard.png").exists()
    assert "NYC Open Data, NYPD Motor Vehicle Collisions" in readme
    assert "data.cityofnewyork.us" in readme


def test_data_readme_documents_provenance() -> None:
    """data/README.md documents endpoint, window, and the fetch record."""
    text = (ROOT / "data" / "README.md").read_text()
    assert "h9gi-nx95" in text
    assert "data.cityofnewyork.us/resource/h9gi-nx95.json" in text
    assert "TLC" in text  # the TLC non-use note


def test_no_secrets_in_tree() -> None:
    """No credentials or keys anywhere in the day folder (except .venv)."""
    offenders: list[str] = []
    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        if ".venv" in path.parts or "__pycache__" in path.parts:
            continue
        if path.suffix in {".png", ".sqlite"}:
            continue
        try:
            text = path.read_text(errors="strict")
        except (UnicodeDecodeError, OSError):
            continue
        for pattern in SECRET_PATTERNS:
            if re.search(pattern, text, re.IGNORECASE):
                offenders.append(f"{path.relative_to(ROOT)}: {pattern}")
    assert offenders == [], offenders


def test_gitignore_matches_plan() -> None:
    """.gitignore names only the three large/synthetic files (plan §3.4)."""
    lines = (ROOT / ".gitignore").read_text().splitlines()
    assert "data/raw/crashes.json" in lines
    assert "data/raw/borough_boundaries.json" in lines
    # The plan keeps the scaffold's glob line for the synthetic file.
    assert "data/raw/*_synthetic.json" in lines
    assert not any(line.strip() in {"data/", "data/*", "data/**"} for line in lines)
