"""Day 22 — metric-formula tests: hand-computed values, band edges, edge cases.

Every formula is checked against a value computed by hand here, not by
re-calling the function under test with the same inputs.
"""

from __future__ import annotations

from datetime import date

from src.analysis import (
    close_speed_score,
    contributor_breadth_score,
    count_releases_12mo,
    issue_closure_rate,
    issue_responsiveness_score,
    latest_stable_release,
    median_days_to_close,
    momentum_score,
    push_recency_score,
    release_cadence_days,
    release_cadence_score,
    stars_per_fork,
    stars_per_year,
    top_10_share,
)

FETCH = date(2026, 11, 29)


def test_issue_closure_rate_hand_computed() -> None:
    # cpython probe check, brief §3.1: 72,363 / 79,247 = 0.913142...
    assert issue_closure_rate(72363, 79247) == 72363 / 79247
    assert issue_closure_rate(0, 100) == 0.0
    assert issue_closure_rate(10, 0) is None
    assert issue_closure_rate(None, 100) is None
    assert issue_closure_rate(10, None) is None


def test_median_days_to_close_excludes_prs() -> None:
    # 3 closed issues (2, 4, 10 days) + 1 closed PR (1 day, must be dropped)
    # + 1 open issue (no closed_at). Median of [2, 4, 10] = 4.
    items: list[dict[str, object]] = [
        {"created_at": "2026-11-01T00:00:00Z", "closed_at": "2026-11-03T00:00:00Z"},
        {"created_at": "2026-11-01T00:00:00Z", "closed_at": "2026-11-05T00:00:00Z"},
        {"created_at": "2026-11-01T00:00:00Z", "closed_at": "2026-11-11T00:00:00Z"},
        {
            "created_at": "2026-11-01T00:00:00Z",
            "closed_at": "2026-11-02T00:00:00Z",
            "pull_request": {"url": "x"},
        },
        {"created_at": "2026-11-20T00:00:00Z", "closed_at": None},
    ]
    assert median_days_to_close(items) == 4.0
    assert median_days_to_close([]) is None
    assert median_days_to_close(None) is None
    single: list[dict[str, object]] = [{"created_at": "2026-11-20T00:00:00Z"}]
    assert median_days_to_close(single) is None


def test_release_cadence_days() -> None:
    # 365 / 12 = 30.4166...
    assert release_cadence_days(12) == 365.0 / 12
    assert release_cadence_days(1) == 365.0
    assert release_cadence_days(0) == 0.0
    assert release_cadence_days(None) is None


def test_stars_per_year_and_fork() -> None:
    # Repo created 2016-11-29: exactly 10 years before the fetch date
    # (3652 days incl. leap days 2020, 2024 → 3652/365.25 = 9.9986...).
    # Hand-check via the same arithmetic the function documents.
    age = (FETCH - date(2016, 11, 29)).days / 365.25
    assert stars_per_year(100_000, "2016-11-29T00:00:00Z", FETCH) == 100_000 / age
    assert stars_per_year(None, "2016-11-29T00:00:00Z", FETCH) is None
    assert stars_per_year(100, None, FETCH) is None
    assert stars_per_year(100, "not-a-date", FETCH) is None
    assert stars_per_fork(200_000, 50_000) == 4.0
    assert stars_per_fork(100, 0) is None
    assert stars_per_fork(None, 10) is None


def test_top_10_share_hand_computed() -> None:
    # Top 10 sum 550, total 1000 → 0.55.
    contributions = [100, 90, 80, 70, 60, 50, 40, 30, 20, 10] + [5] * 90
    assert top_10_share(contributions) == 550 / 1000
    assert top_10_share([]) is None
    assert top_10_share(None) is None
    assert top_10_share([0, 0, 0]) is None


def test_push_recency_band_edges() -> None:
    assert push_recency_score(0) == 100
    assert push_recency_score(1) == 100
    assert push_recency_score(2) == 80
    assert push_recency_score(7) == 80
    assert push_recency_score(8) == 60
    assert push_recency_score(30) == 60
    assert push_recency_score(31) == 40
    assert push_recency_score(90) == 40
    assert push_recency_score(91) == 20
    assert push_recency_score(180) == 20
    assert push_recency_score(181) == 0
    assert push_recency_score(None) is None


def test_release_cadence_band_edges() -> None:
    assert release_cadence_score(12) == 100
    assert release_cadence_score(11) == 80
    assert release_cadence_score(6) == 80
    assert release_cadence_score(5) == 60
    assert release_cadence_score(4) == 60
    assert release_cadence_score(3) == 40
    assert release_cadence_score(2) == 40
    assert release_cadence_score(1) == 20
    assert release_cadence_score(0) == 0
    assert release_cadence_score(None) is None


def test_close_speed_band_edges() -> None:
    assert close_speed_score(7) == 100
    assert close_speed_score(8) == 80
    assert close_speed_score(14) == 80
    assert close_speed_score(15) == 60
    assert close_speed_score(30) == 60
    assert close_speed_score(31) == 40
    assert close_speed_score(60) == 40
    assert close_speed_score(61) == 20
    assert close_speed_score(90) == 20
    assert close_speed_score(91) == 0
    assert close_speed_score(None) == 0


def test_issue_responsiveness_formula() -> None:
    # 0.5 × 0.8 × 100 + 0.5 × 100 (median 5d) = 40 + 50 = 90.
    assert issue_responsiveness_score(0.8, 5.0) == 90.0
    # Ratio capped at 1: 0.5 × 100 + 0.5 × 0 (no sample) = 50.
    assert issue_responsiveness_score(1.5, None) == 50.0
    assert issue_responsiveness_score(None, 5.0) is None


def test_contributor_breadth_formula() -> None:
    # 0.5 × min(2000/1000,1) × 100 + 0.5 × (1 − 0.2) × 100 = 50 + 40 = 90.
    assert contributor_breadth_score(2000, 0.2) == 90.0
    # Contributors capped at 1000: 0.5 × 100 + 0.5 × (1 − 0.5) × 100 = 75.
    assert contributor_breadth_score(5000, 0.5) == 75.0
    assert contributor_breadth_score(None, 0.2) is None
    assert contributor_breadth_score(1000, None) is None


def test_momentum_weighting() -> None:
    # 0.30×100 + 0.25×80 + 0.25×90 + 0.20×75 = 30 + 20 + 22.5 + 15 = 87.5.
    assert momentum_score(100, 80, 90.0, 75.0) == 87.5
    assert momentum_score(0, 0, 0.0, 0.0) == 0.0
    assert momentum_score(None, 80, 90.0, 75.0) is None
    assert momentum_score(100, 80, None, 75.0) is None


def test_stable_release_filter_and_typescript_tags() -> None:
    releases = [
        {
            "tag_name": "v2.0.0",
            "published_at": "2026-11-01T00:00:00Z",
            "prerelease": False,
            "draft": False,
        },
        {
            "tag_name": "v2.1.0-rc1",
            "published_at": "2026-11-20T00:00:00Z",
            "prerelease": True,
            "draft": False,
        },
        {
            "tag_name": "v1.9.0",
            "published_at": "2026-10-01T00:00:00Z",
            "prerelease": False,
            "draft": True,
        },
        {
            "tag_name": "v1.8.0",
            "published_at": "2025-06-01T00:00:00Z",
            "prerelease": False,
            "draft": False,
        },
    ]
    assert count_releases_12mo(releases, "react/react", date(2025, 11, 29)) == 1
    latest = latest_stable_release(releases, "react/react")
    assert latest is not None and latest["tag_name"] == "v2.0.0"
    # TypeScript: vscode-typescript/ tags are not compiler releases.
    ts_releases = [
        {
            "tag_name": "vscode-typescript/v1.0.2",
            "published_at": "2026-11-06T00:00:00Z",
            "prerelease": False,
            "draft": False,
        },
        {
            "tag_name": "v5.9.0",
            "published_at": "2026-10-01T00:00:00Z",
            "prerelease": False,
            "draft": False,
        },
    ]
    assert (
        count_releases_12mo(ts_releases, "microsoft/typescript", date(2025, 11, 29))
        == 1
    )
    latest_ts = latest_stable_release(ts_releases, "microsoft/typescript")
    assert latest_ts is not None and latest_ts["tag_name"] == "v5.9.0"
    assert latest_stable_release([], "react/react") is None
