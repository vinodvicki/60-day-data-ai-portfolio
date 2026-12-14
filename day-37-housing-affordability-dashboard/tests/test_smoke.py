"""Smoke: app imports, caveats present, deliverable files exist."""

from __future__ import annotations

from pathlib import Path

from src import app


def test_app_caveats() -> None:
    assert "not mortgage affordability" in app.CAVEAT
    assert "not a median sale" in app.CAVEAT
    assert "30%" in app.CAVEAT
    assert "Zillow Research" in app.ATTRIBUTION
    assert "FHFA" in app.ATTRIBUTION


def test_deliverables_exist(root: Path) -> None:
    for relative in (
        "README.md",
        "data/README.md",
        "docs/affordability_definitions.md",
        "outputs/insights_summary.md",
        "notebooks/analysis.ipynb",
        "screenshots/dashboard.png",
    ):
        path = root / relative
        assert path.exists() and path.stat().st_size > 500, relative
    screenshot = root / "screenshots" / "dashboard.png"
    assert screenshot.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


def test_app_runs_without_exception(root: Path) -> None:
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file(str(root / "src" / "app.py")).run(timeout=120)
    assert not at.exception
    assert len(at.tabs) == 5
