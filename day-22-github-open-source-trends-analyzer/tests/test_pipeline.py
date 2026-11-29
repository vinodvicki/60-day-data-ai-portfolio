"""Day 22 — pipeline tests: raw-file shape, processed files, offline rebuild, SQLite."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pandas as pd

from src.data_pipeline import (
    RAW_SUFFIXES,
    REPOS,
    build_processed,
    generate_synthetic_repo,
    parse_contributor_count,
)

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"

PROCESSED_FILES: list[str] = [
    "data_source.json",
    "repo_summary.csv",
    "issue_activity.csv",
    "releases.csv",
    "momentum.csv",
    "summary_stats.csv",
    "github_trends.sqlite",
]


def test_raw_files_exist_and_shape() -> None:
    """60 raw files (6 × 10 repos), each under 1 MB, with the expected payload shapes."""
    for _repo, slug in REPOS:
        for suffix in RAW_SUFFIXES:
            path = RAW_DIR / f"{slug}_{suffix}.json"
            assert path.exists(), f"missing raw file {path}"
            assert path.stat().st_size < 1_000_000, f"{path} over 1 MB"
        repo = json.loads((RAW_DIR / f"{slug}_repo.json").read_text(encoding="utf-8"))
        assert "stargazers_count" in repo and "full_name" in repo
        releases = json.loads(
            (RAW_DIR / f"{slug}_releases.json").read_text(encoding="utf-8")
        )
        assert isinstance(releases, list) and len(releases) >= 1
        count = json.loads(
            (RAW_DIR / f"{slug}_contributors_count.json").read_text(encoding="utf-8")
        )
        assert count["count"] >= 1
        top100 = json.loads(
            (RAW_DIR / f"{slug}_contributors_top100.json").read_text(encoding="utf-8")
        )
        assert isinstance(top100, list) and len(top100) >= 1
        assert "login" in top100[0] and "contributions" in top100[0]
        issues = json.loads(
            (RAW_DIR / f"{slug}_issues.json").read_text(encoding="utf-8")
        )
        assert isinstance(issues, list)
        search = json.loads(
            (RAW_DIR / f"{slug}_search.json").read_text(encoding="utf-8")
        )
        for key in ("total", "open", "closed", "created_90d", "closed_90d"):
            assert key in search
            assert search[key].get("total_count") is not None or search[key].get(
                "fallback"
            )


def test_data_total_under_5mb() -> None:
    """Day data total under 5 MB (plan §3)."""
    total = sum(p.stat().st_size for p in (RAW_DIR).rglob("*") if p.is_file())
    total += sum(p.stat().st_size for p in PROCESSED_DIR.rglob("*") if p.is_file())
    assert total < 5_000_000, f"data total {total} bytes over 5 MB"


def test_processed_files_exist_and_shape() -> None:
    """The 7 frozen processed files exist with the right row counts and columns."""
    for name in PROCESSED_FILES:
        assert (PROCESSED_DIR / name).exists(), f"missing processed file {name}"
    summary = pd.read_csv(PROCESSED_DIR / "repo_summary.csv")
    assert len(summary) == 10
    assert set(summary["repo"]) == {repo for repo, _ in REPOS}
    assert summary["stars"].min() > 0
    activity = pd.read_csv(PROCESSED_DIR / "issue_activity.csv")
    assert len(activity) == 10
    assert (
        activity["total_issues"] == activity["open_issues"] + activity["closed_issues"]
    ).all()
    assert (
        (activity["issue_closure_rate"] >= 0) & (activity["issue_closure_rate"] <= 1)
    ).all()
    releases = pd.read_csv(PROCESSED_DIR / "releases.csv")
    assert len(releases) == 10
    assert (releases["release_count_12mo"] >= 1).all()
    momentum = pd.read_csv(PROCESSED_DIR / "momentum.csv")
    assert len(momentum) == 10
    for col in (
        "push_recency",
        "release_cadence_score",
        "issue_responsiveness",
        "contributor_breadth",
    ):
        assert col in momentum.columns
        assert momentum[col].notna().all(), f"missing sub-score in {col}"
    assert ((momentum["momentum"] >= 0) & (momentum["momentum"] <= 100)).all()
    # Composite equals the fixed-weight formula of its four sub-scores.
    recomputed = (
        0.30 * momentum["push_recency"]
        + 0.25 * momentum["release_cadence_score"]
        + 0.25 * momentum["issue_responsiveness"]
        + 0.20 * momentum["contributor_breadth"]
    ).round(1)
    assert (recomputed == momentum["momentum"]).all()
    stats = pd.read_csv(PROCESSED_DIR / "summary_stats.csv")
    assert len(stats) >= 6
    data_source = json.loads(
        (PROCESSED_DIR / "data_source.json").read_text(encoding="utf-8")
    )
    assert data_source["fetch_date"] == "2026-11-29"
    assert data_source["synthetic"] is False


def test_typescript_language_as_returned() -> None:
    """microsoft/typescript displays the API-returned language as-is (brief §1.6)."""
    summary = pd.read_csv(PROCESSED_DIR / "repo_summary.csv")
    row = summary[summary["repo"] == "microsoft/typescript"].iloc[0]
    assert row["language"] == "Go"


def test_sqlite_tables_and_row_counts() -> None:
    """SQLite DB has the 4 tables, 10 rows each, matching the CSVs."""
    db_path = PROCESSED_DIR / "github_trends.sqlite"
    conn = sqlite3.connect(db_path)
    try:
        for table in ("repos", "issue_activity", "releases", "momentum"):
            count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            assert count == 10, f"{table} has {count} rows, expected 10"
        top = conn.execute(
            "SELECT repo, momentum FROM momentum ORDER BY momentum DESC LIMIT 1"
        ).fetchone()
        assert top is not None and top[1] > 0
    finally:
        conn.close()


def test_offline_rebuild_reproduces_processed() -> None:
    """Offline rebuild from the raw cache reproduces the same row counts."""
    before = {
        name: pd.read_csv(PROCESSED_DIR / name)
        for name in (
            "repo_summary.csv",
            "issue_activity.csv",
            "releases.csv",
            "momentum.csv",
        )
    }
    build_processed(ROOT)
    for name, frame in before.items():
        rebuilt = pd.read_csv(PROCESSED_DIR / name)
        assert len(rebuilt) == len(frame)
        pd.testing.assert_frame_equal(rebuilt, frame)


def test_parse_contributor_count_from_link_header() -> None:
    """Contributor total comes from the Link header rel=last page number."""
    header = (
        '<https://api.github.com/repos/x/y/contributors?per_page=1&page=2>; rel="next", '
        '<https://api.github.com/repos/x/y/contributors?per_page=1&page=9087>; rel="last"'
    )
    assert parse_contributor_count(header, [{"login": "a"}]) == 9087
    assert parse_contributor_count(None, [{"login": "a"}, {"login": "b"}]) == 2
    assert parse_contributor_count("", [{"login": "a"}]) == 1


def test_synthetic_fallback_is_plausible_and_labelled() -> None:
    """Synthetic generator (seed 42) stays in the plausible ranges of brief §4."""
    payload = generate_synthetic_repo("example/repo", "example_repo")
    stars = int(payload["repo"]["stargazers_count"])
    assert 10_000 <= stars <= 250_000
    assert 500 <= int(payload["contributors_count"]["count"]) <= 9_000
    assert 5 <= len(payload["releases"]) <= 100
    # Same schema as the real raws, so the offline builder can read it.
    assert (
        "search" in payload and "issues" in payload and "contributors_top100" in payload
    )
