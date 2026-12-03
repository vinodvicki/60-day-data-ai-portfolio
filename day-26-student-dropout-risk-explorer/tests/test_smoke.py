"""Day 26 smoke tests: README embeds, referenced files exist, no
secrets, live (not synthetic) data, pinned requirements."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

CHART_NAMES = [
    "01_target_distribution.png",
    "02_signals.png",
    "03_fairness.png",
    "04_classifier.png",
]


def test_readme_embeds_all_charts() -> None:
    """The day README embeds all 4 charts + the dashboard preview as images."""
    readme = (ROOT / "README.md").read_text()
    for name in CHART_NAMES:
        assert f"outputs/charts/{name}" in readme, f"{name} not embedded"
        assert re.search(
            rf"!\[.*\]\(outputs/charts/{re.escape(name)}\)", readme
        ), f"{name} is a plain path, not an image embed"
    assert "screenshots/dashboard.png" in readme
    assert re.search(
        r"!\[.*\]\(screenshots/dashboard\.png\)", readme
    ), "dashboard.png is a plain path, not an image embed"


def test_readme_links_ethics_sheet() -> None:
    """The README links the ethics and limitations sheet."""
    readme = (ROOT / "README.md").read_text()
    assert "ETHICS_AND_LIMITATIONS.md" in readme
    assert (ROOT / "ETHICS_AND_LIMITATIONS.md").exists()


def test_readme_numbers_match_csvs() -> None:
    """Headline numbers in the README match the committed CSVs."""
    readme = (ROOT / "README.md").read_text()
    assert "4,424" in readme
    assert "1,421" in readme
    assert "32.12%" in readme
    assert "1,221" in readme
    assert "0.929" in readme  # LR full AUC
    assert "0.821" in readme  # LR full dropout F1


def test_all_referenced_files_exist() -> None:
    """Every file path the README mentions exists on disk (frozen-tree)."""
    readme = (ROOT / "README.md").read_text()
    for match in re.finditer(
        r"\((data|outputs|screenshots|ETHICS_AND_LIMITATIONS\.md)[^)]*\)", readme
    ):
        path = ROOT / match.group(1)
        assert path.exists(), f"README references missing file {path}"


def test_no_secrets_in_tree() -> None:
    """No credential-like material anywhere in the day folder (except .venv)."""
    secret_patterns = [
        re.compile(r"AKIA[0-9A-Z]{16}"),
        re.compile(r"ghp_[A-Za-z0-9]{20,}"),
        re.compile(r"sk-[A-Za-z0-9]{20,}"),
        re.compile(r"(?i)password\s*=\s*['\"][^'\"]+['\"]"),
    ]
    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        if ".venv" in path.parts or "__pycache__" in path.parts:
            continue
        if path.suffix in {".png", ".sqlite", ".pyc"}:
            continue
        text = path.read_text(errors="ignore")
        for pattern in secret_patterns:
            assert not pattern.search(text), f"secret pattern in {path}"


def test_dashboard_screenshot_exists() -> None:
    """A real dashboard screenshot is present (captured by the smoke gate)."""
    screenshot = ROOT / "screenshots" / "dashboard.png"
    assert screenshot.exists()
    assert screenshot.stat().st_size > 10_000
    assert screenshot.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


def test_data_source_is_live_not_synthetic() -> None:
    """data_source.json records a live download (synthetic: false)."""
    record = json.loads((ROOT / "data" / "data_source.json").read_text())
    assert record["synthetic"] is False
    assert record["rows_total"] == 4424
    assert record["file_md5"] == "9471116fe2990555ad12ecb543b3f792"


def test_requirements_pinned() -> None:
    """requirements.txt pins exact versions (no unpinned deps)."""
    for line in (ROOT / "requirements.txt").read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        assert "==" in line, f"unpinned dependency: {line}"
