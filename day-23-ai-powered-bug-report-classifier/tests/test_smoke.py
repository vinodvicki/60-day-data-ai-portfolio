"""Day 23 — smoke tests: README embeds the charts, no secrets in the tree."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

CHART_NAMES: list[str] = [
    "01_class_distribution.png",
    "02_confusion_matrix.png",
    "03_calibration.png",
    "04_per_class_performance.png",
]


def test_readme_embeds_all_four_charts() -> None:
    """README Visuals section embeds all 4 charts and the dashboard screenshot."""
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "PLACEHOLDER" not in readme
    for name in CHART_NAMES:
        assert name in readme, f"README does not embed {name}"
        assert (ROOT / "outputs" / "charts" / name).exists()
    assert "screenshots/dashboard.png" in readme
    assert (ROOT / "screenshots" / "dashboard.png").exists()


def test_no_secrets_in_tree() -> None:
    """No token, key, or credential material anywhere in the day folder.

    Token-shaped regexes, not bare substrings: the committed raw data is
    verbatim public GitHub issue text, and ordinary words in it contain
    "sk-" (e.g. "disk-lru-cache", "disk-sizelimit") — a bare-substring
    scan false-positives on real data. A credential is a token-shaped
    string (prefix + 20 or more token characters), which issue text
    does not contain.
    """
    import re

    patterns = [
        re.compile(r"ghp_[A-Za-z0-9]{20,}"),
        re.compile(r"github_pat_[A-Za-z0-9_]{20,}"),
        re.compile(r"sk-[A-Za-z0-9]{20,}"),
        re.compile(r"api_key\s*[:=]"),
    ]
    for path in ROOT.rglob("*"):
        # This file itself names the token patterns it scans for.
        if path.resolve() == Path(__file__).resolve():
            continue
        if (
            path.is_file()
            and ".venv" not in path.parts
            and path.suffix
            in {
                ".py",
                ".md",
                ".toml",
                ".txt",
                ".json",
                ".yaml",
                ".ipynb",
            }
        ):
            text = path.read_text(encoding="utf-8", errors="ignore")
            for pattern in patterns:
                assert not pattern.search(text), f"{pattern.pattern} found in {path}"


def test_gitignore_keeps_data_committed() -> None:
    """.gitignore must NOT exclude data/ — only synthetic fallback files."""
    gitignore = (ROOT / ".gitignore").read_text(encoding="utf-8")
    assert "data/raw/*_synthetic.json" in gitignore
    broad_patterns = {
        "data",
        "data/",
        "data/*",
        "data/**",
        "data/raw",
        "data/raw/",
        "data/raw/*",
        "data/raw/*.json",
    }
    lines = {line.strip() for line in gitignore.splitlines() if line.strip()}
    assert not (
        lines & broad_patterns
    ), f"broad data exclusion in .gitignore: {lines & broad_patterns}"


def test_processed_files_all_present() -> None:
    """The 6 frozen processed files are all committed (plan §4)."""
    for name in (
        "data_source.json",
        "issues.csv",
        "metrics.csv",
        "calibration.csv",
        "confusion_matrix.csv",
        "predictions.csv",
    ):
        assert (ROOT / "data" / "processed" / name).exists(), f"missing {name}"
