"""Day 22 — smoke tests: README embeds the charts, no secrets in the tree."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

CHART_NAMES: list[str] = [
    "01_stars_and_growth.png",
    "02_issue_activity.png",
    "03_release_cadence.png",
    "04_maintenance_momentum.png",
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
    """No token, key, or credential material anywhere in the day folder."""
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
            for token in ("ghp_", "github_pat_", "sk-", "api_key"):
                assert token not in text, f"{token} found in {path}"
            # GITHUB_TOKEN may appear only as the env-var name, never with a value.
            assert "GITHUB_TOKEN=" not in text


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
