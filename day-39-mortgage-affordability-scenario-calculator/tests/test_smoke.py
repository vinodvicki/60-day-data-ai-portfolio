"""Smoke: charts/screenshot/notebook/app artefacts exist and parse."""

from __future__ import annotations

import ast
import json
from pathlib import Path

EXPECTED_CHARTS = [
    "01_state_front_dti.png",
    "02_rate_down_heatmap.png",
    "03_tornado_sensitivity.png",
    "04_amortisation_paths.png",
    "05_pmms_rate_history.png",
]


def test_charts_exist(root: Path) -> None:
    for name in EXPECTED_CHARTS:
        path = root / "outputs" / "charts" / name
        assert path.exists() and path.stat().st_size > 10_000, name
        assert path.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


def test_screenshot_real_and_small(root: Path) -> None:
    path = root / "screenshots" / "dashboard.png"
    assert path.exists()
    assert 10_000 < path.stat().st_size < 1_000_000
    assert path.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


def test_notebook_executed_no_errors(root: Path) -> None:
    notebook = json.loads((root / "notebooks" / "analysis.ipynb").read_text())
    errors = [
        output
        for cell in notebook["cells"]
        for output in cell.get("outputs", [])
        if output.get("output_type") == "error"
    ]
    assert errors == []
    code_cells = [c for c in notebook["cells"] if c["cell_type"] == "code"]
    assert all(c.get("execution_count") for c in code_cells)


def test_app_parses(root: Path) -> None:
    ast.parse((root / "src" / "app.py").read_text())


def test_gitignore_does_not_exclude_data(root: Path) -> None:
    lines = [
        line.strip()
        for line in (root / ".gitignore").read_text().splitlines()
        if line.strip() and not line.startswith("#")
    ]
    assert "data/" not in lines and "data" not in lines
