"""Day 24 — smoke tests: README embeds the 4 charts + dashboard preview,
all referenced files exist, no secrets in the tree."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# A secret looks like a long token/credential assignment — not a pinned
# version number, a URL, or a hash. Keep the pattern narrow to avoid
# false positives on requirements pins and chart filenames.
SECRET_PATTERNS = [
    re.compile(
        r"(?i)(api[_-]?key|secret|password|token)\s*[:=]\s*['\"][A-Za-z0-9_\-]{16,}['\"]"
    ),
    re.compile(r"ghp_[A-Za-z0-9]{20,}"),
    re.compile(r"github_pat_[A-Za-z0-9_]{20,}"),
]

SKIP_DIRS = {".venv", ".git", "__pycache__", ".mypy_cache", ".ruff_cache"}
SKIP_SUFFIXES = {".png"}


def test_readme_exists() -> None:
    """The README exists and is non-empty."""
    assert (ROOT / "README.md").read_text().strip() != ""


def test_data_readme_exists() -> None:
    """The data README exists."""
    assert (ROOT / "data" / "README.md").exists()


def test_readme_embeds_all_four_charts() -> None:
    """The README Visuals section embeds all 4 charts."""
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for chart in (
        "01_trend_new_repos.png",
        "02_momentum_ranking.png",
        "03_cluster_scatter.png",
        "04_nlp_top_terms.png",
    ):
        assert chart in readme, f"README does not embed {chart}"
        assert (ROOT / "outputs" / "charts" / chart).exists()


def test_readme_states_limitations() -> None:
    """The README discloses sampling limitations (plan §7)."""
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for phrase in (
        "survivorship bias",
        "lower bound",
        "total_count is an estimate",
        "Linguist",
    ):
        assert phrase in readme, f"README missing limitation phrase: {phrase}"


def test_dashboard_screenshot_exists() -> None:
    """A real dashboard screenshot is present (captured by the smoke gate)."""
    screenshot = ROOT / "screenshots" / "dashboard.png"
    assert screenshot.exists()
    assert screenshot.stat().st_size > 10_000
    assert screenshot.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


def test_no_secrets_in_tree() -> None:
    """No credential-like strings are committed anywhere in the tree."""
    offenders: list[str] = []
    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if path.suffix in SKIP_SUFFIXES:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for pattern in SECRET_PATTERNS:
            if pattern.search(text):
                offenders.append(f"{path.relative_to(ROOT)}: {pattern.pattern[:40]}")
    assert not offenders, "; ".join(offenders)


def test_gitignore_does_not_exclude_data() -> None:
    """The .gitignore must NOT exclude data/ (Day 1 lesson) — only the
    synthetic fallback files are git-ignored."""
    lines = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    patterns = [
        line.strip()
        for line in lines
        if line.strip() and not line.strip().startswith("#")
    ]
    assert not any(
        pattern in ("data", "data/", "data/*", "data/**") for pattern in patterns
    ), patterns
    assert "data/raw/*_synthetic.json" in patterns


def test_requirements_pinned() -> None:
    """requirements.txt pins exact == versions (no unpinned deps)."""
    lines = (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines()
    pinned = [line for line in lines if line.strip() and not line.startswith("#")]
    assert pinned, "requirements.txt has no pinned deps"
    for line in pinned:
        assert "==" in line, f"unpinned requirement: {line}"
