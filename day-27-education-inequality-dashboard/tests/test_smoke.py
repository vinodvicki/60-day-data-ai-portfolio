"""Day 27 smoke: README embeds the charts + attribution; no secrets."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

ATTRIBUTION = "Urban Institute Education Data Portal"


def test_readme_embeds_all_charts_and_attribution() -> None:
    """README Visuals section embeds the 4 chart images; attribution present."""
    text = (ROOT / "README.md").read_text()
    for name in [
        "01_funding_vs_graduation.png",
        "02_quintile_gap.png",
        "03_poverty_trends.png",
        "04_classifier.png",
    ]:
        assert f"outputs/charts/{name}" in text, name
        assert (ROOT / "outputs" / "charts" / name).exists(), name
    assert ATTRIBUTION in text
    assert "educationdata.urban.org" in text


def test_dashboard_preview_exists() -> None:
    """The dashboard screenshot the README references exists."""
    assert (ROOT / "screenshots" / "dashboard.png").exists()
    assert (ROOT / "screenshots" / "dashboard.png").stat().st_size > 10_000


def test_data_readme_documents_provenance() -> None:
    """data/README.md names the source, endpoints, states and access date."""
    text = (ROOT / "data" / "README.md").read_text()
    for token in [
        "Urban Institute",
        "educationdata.urban.org",
        "2026-12-04",
        "California",
        "Wyoming",
        "2015",
        "2019",
    ]:
        assert token in text, token


def test_gitignore_does_not_exclude_data() -> None:
    """`.gitignore` must NOT exclude `data/`; only the synthetic file is ignored."""
    lines = (ROOT / ".gitignore").read_text().splitlines()
    assert not any(line.strip() in {"data/", "data/*"} for line in lines)
    assert any("panel_synthetic.csv" in line for line in lines)


def test_no_secrets_in_tree() -> None:
    """No credential-like strings in the day tree (excluding .venv)."""
    secret_patterns = [
        re.compile(r"AKIA[0-9A-Z]{16}"),
        re.compile(r"sk-[A-Za-z0-9]{20,}"),
        re.compile(r"api[_-]?key\s*=\s*['\"][^'\"]+['\"]", re.IGNORECASE),
        re.compile(r"password\s*=\s*['\"][^'\"]+['\"]", re.IGNORECASE),
    ]
    for path in ROOT.rglob("*"):
        if ".venv" in path.parts or ".mypy_cache" in path.parts:
            continue
        if path.is_file() and path.suffix in {
            ".py",
            ".md",
            ".toml",
            ".txt",
            ".yaml",
            ".json",
            ".ipynb",
        }:
            text = path.read_text(errors="ignore")
            for pattern in secret_patterns:
                assert not pattern.search(text), f"{path}: {pattern.pattern}"
