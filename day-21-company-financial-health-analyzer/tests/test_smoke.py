"""Day 21 — smoke tests: README embeds, referenced files, no secrets,
pinned dependencies, .gitignore rules.
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHARTS = [
    "outputs/charts/01_revenue_growth.png",
    "outputs/charts/02_margins.png",
    "outputs/charts/03_leverage_liquidity.png",
    "outputs/charts/04_zscore.png",
]
SECRET_PATTERNS = [
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"sk-[A-Za-z0-9]{20,}"),
    re.compile(r"ghp_[A-Za-z0-9]{20,}"),
    re.compile(r"xox[baprs]-[A-Za-z0-9-]{10,}"),
]


def _text_files() -> list[Path]:
    """All tracked text files in the day folder (no venv, no caches)."""
    skip = {
        ".venv",
        "__pycache__",
        ".git",
        ".pytest_cache",
        ".mypy_cache",
        ".ruff_cache",
    }
    out: list[Path] = []
    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        if any(part in skip for part in path.parts):
            continue
        if path.suffix in {
            ".py",
            ".md",
            ".txt",
            ".toml",
            ".json",
            ".yml",
            ".yaml",
            ".csv",
        }:
            out.append(path)
    return out


def test_readme_embeds_all_charts() -> None:
    readme = (ROOT / "README.md").read_text()
    assert readme.strip() != ""
    for chart in CHARTS:
        assert f"]({chart})" in readme, f"README does not embed {chart}"
        assert (ROOT / chart).exists(), f"embedded chart missing on disk: {chart}"
    assert "screenshots/dashboard.png" in readme
    assert (ROOT / "screenshots" / "dashboard.png").exists()


def test_readme_states_limitations() -> None:
    readme = (ROOT / "README.md").read_text().lower()
    assert "not investment advice" in readme
    assert "altman" in readme
    assert "fiscal year" in readme


def test_no_secrets_in_tree() -> None:
    for path in _text_files():
        text = path.read_text(errors="ignore")
        for pattern in SECRET_PATTERNS:
            assert not pattern.search(text), f"{path} matches {pattern.pattern}"


def test_requirements_pinned() -> None:
    lines = [
        line.strip()
        for line in (ROOT / "requirements.txt").read_text().splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]
    assert lines, "requirements.txt is empty"
    for line in lines:
        assert "==" in line, f"unpinned requirement: {line}"


def test_gitignore_rules() -> None:
    gitignore = (ROOT / ".gitignore").read_text()
    assert "data/" not in gitignore.replace(
        "data/raw/", ""
    ), ".gitignore excludes data/"
    assert "data/raw/*_companyfacts.json" in gitignore
    assert "data/raw/*_synthetic.json" in gitignore


def test_data_readme_exists_and_documents_gaps() -> None:
    text = (ROOT / "data" / "README.md").read_text()
    assert "EDGAR" in text
    assert "GrossProfit" in text or "gross profit" in text.lower()
    assert "companyfacts_manifest.json" in text
