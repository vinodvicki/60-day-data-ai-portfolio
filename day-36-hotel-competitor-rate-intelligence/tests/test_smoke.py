"""Smoke: app module imports, caveat present, screenshot + docs exist."""

from __future__ import annotations

from pathlib import Path

from src import app


def test_app_caveat_and_root(root: Path) -> None:
    assert "not" in app.CAVEAT and "published rack/BAR" in app.CAVEAT
    assert "not a competitor set" in app.CAVEAT
    assert "currency units as recorded" in app.CAVEAT.lower()
    assert app.project_root() == root
    monthly = app.load_csv("monthly_adr_index.csv")
    stats = app.whole_window(monthly, "City Hotel")
    assert stats["adr"] > stats["index"]  # ADR ~107.9, index ~104.7
    assert stats["eligible_bookings"] == 45_149


def test_screenshot_and_docs_exist(root: Path) -> None:
    screenshot = root / "screenshots" / "dashboard.png"
    assert screenshot.exists() and 10_000 < screenshot.stat().st_size < 1_000_000
    for relative in (
        "README.md",
        "data/README.md",
        "docs/rate_definitions.md",
        "docs/power_bi_measures.md",
        "outputs/insights_summary.md",
        "notebooks/analysis.ipynb",
        "LICENSE",
        "pyproject.toml",
        "requirements.txt",
        "src/requirements.txt",
    ):
        assert (root / relative).exists(), relative
    gitignore = (root / ".gitignore").read_text()
    assert "data/raw/hotels.csv" in gitignore
    assert "\ndata/\n" not in gitignore  # must NOT exclude data/ generally
