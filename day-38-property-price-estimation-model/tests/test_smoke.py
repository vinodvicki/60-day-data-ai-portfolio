"""Streamlit app smoke test via AppTest (plan §6.2)."""

from __future__ import annotations

from pathlib import Path

from streamlit.testing.v1 import AppTest


def test_app_runs_without_exception(root: Path) -> None:
    app = AppTest.from_file(str(root / "src" / "app.py"), default_timeout=120)
    app.run()
    assert not app.exception
    assert len(app.tabs) == 5
    assert any("not a valuation" in str(w.value) for w in app.warning)
    assert len(app.metric) >= 6  # overview KPIs + what-if estimate
