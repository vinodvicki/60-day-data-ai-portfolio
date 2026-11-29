"""Day 22 — pure metric functions for the GitHub Open-Source Trends Analyzer.

No I/O in this module. Every metric returns ``None`` (never 0) when an
input is missing, so a missing value is shown as n/a, not as a
zero-valued metric. Definitions are frozen in ``research_brief.md`` §3
and ``plan.md`` §3.1; this module implements them and nothing else.

The maintenance-momentum score is a fixed-weight formula
(0.30 / 0.25 / 0.25 / 0.20), not a trained model and not a prediction.
"""

from __future__ import annotations

import re
import statistics
from datetime import date, datetime

# Momentum weights (brief §3.5, fixed).
W_PUSH = 0.30
W_RELEASE = 0.25
W_ISSUE = 0.25
W_CONTRIBUTOR = 0.20

# Reference date for all windows (brief §3): the fetch date.
FETCH_DATE = date(2026, 11, 29)
WINDOW_90D_START = date(2026, 8, 31)
WINDOW_12MO_START = date(2025, 11, 29)


def _div(numerator: float | None, denominator: float | None) -> float | None:
    """Safe division: ``None`` if either input is missing or the denominator is 0."""
    if numerator is None or denominator is None or denominator == 0:
        return None
    return numerator / denominator


def parse_github_date(value: str | None) -> date | None:
    """Parse a GitHub ISO-8601 timestamp (``2026-11-25T10:00:00Z``) to a date."""
    if value is None:
        return None
    try:
        return datetime.fromisoformat(value).date()
    except ValueError:
        return None


def days_between(start: date | None, end: date | None) -> float | None:
    """Days from ``start`` to ``end``; ``None`` if either date is missing."""
    if start is None or end is None:
        return None
    return float((end - start).days)


def issue_closure_rate(
    closed_issues: int | None, total_issues: int | None
) -> float | None:
    """Lifetime issue closure rate: closed / total (0–1)."""
    if closed_issues is None or total_issues is None:
        return None
    return _div(float(closed_issues), float(total_issues))


def median_days_to_close(items: list[dict[str, object]] | None) -> float | None:
    """Median days to close over closed, non-PR items in an issues list.

    Items carrying a ``pull_request`` key are pull requests, not issues,
    and are dropped first (brief §1.3.3). Only items with both
    ``created_at`` and ``closed_at`` contribute. Durations use full
    timestamp precision (fractional days), so an issue closed the same
    day it opened contributes a small positive value, not exactly 0.
    Returns ``None`` when there is no closed non-PR item in the sample.
    """
    if not items:
        return None
    durations: list[float] = []
    for item in items:
        if "pull_request" in item:
            continue
        created = _parse_datetime(_as_str(item.get("created_at")))
        closed = _parse_datetime(_as_str(item.get("closed_at")))
        if created is None or closed is None:
            continue
        durations.append((closed - created).total_seconds() / 86400.0)
    if not durations:
        return None
    return float(statistics.median(durations))


def _parse_datetime(value: str | None) -> datetime | None:
    """Parse a GitHub ISO-8601 timestamp to an aware datetime."""
    if value is None:
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


def closed_non_pr_count(items: list[dict[str, object]] | None) -> int:
    """Number of closed, non-PR items in an issues list (the median sample size)."""
    if not items:
        return 0
    count = 0
    for item in items:
        if "pull_request" in item:
            continue
        if item.get("closed_at") is None:
            continue
        count += 1
    return count


def _as_str(value: object) -> str | None:
    """Return ``value`` as a string, or ``None`` when it is not a string."""
    return value if isinstance(value, str) else None


def release_cadence_days(release_count_12mo: int | None) -> float | None:
    """Mean days between releases over the last 12 months: 365 / count.

    ``None`` when the count is missing; 0.0 when the count is 0 (no
    releases in the window — cannot happen for the final 10 repos).
    """
    if release_count_12mo is None:
        return None
    if release_count_12mo == 0:
        return 0.0
    return 365.0 / float(release_count_12mo)


def stars_per_year(
    stars: int | None, created_at: str | None, fetch_date: date = FETCH_DATE
) -> float | None:
    """Stars per year of repo age — the growth proxy (no star-history endpoint)."""
    if stars is None:
        return None
    created = parse_github_date(created_at)
    if created is None:
        return None
    age_years = (fetch_date - created).days / 365.25
    if age_years <= 0:
        return None
    return stars / age_years


def repo_age_years(
    created_at: str | None, fetch_date: date = FETCH_DATE
) -> float | None:
    """Repo age in years against the fetch date."""
    created = parse_github_date(created_at)
    if created is None:
        return None
    age = (fetch_date - created).days / 365.25
    if age <= 0:
        return None
    return age


def stars_per_fork(stars: int | None, forks: int | None) -> float | None:
    """Stars / forks (community breadth vs adoption signal)."""
    if stars is None or forks is None:
        return None
    return _div(float(stars), float(forks))


def top_10_share(contributions: list[int] | None) -> float | None:
    """Share of top-100 contributions held by the top 10 contributors.

    Labelled "share of top-100 contributions" — an approximation, not a
    whole-repo share, because only the first 100 contributors are fetched.
    """
    if not contributions:
        return None
    total = sum(contributions)
    if total == 0:
        return None
    return sum(contributions[:10]) / total


def push_recency_score(push_age_days: float | None) -> int | None:
    """Push-recency sub-score (0–100) from the age of the last push in days."""
    if push_age_days is None:
        return None
    if push_age_days <= 1:
        return 100
    if push_age_days <= 7:
        return 80
    if push_age_days <= 30:
        return 60
    if push_age_days <= 90:
        return 40
    if push_age_days <= 180:
        return 20
    return 0


def release_cadence_score(release_count_12mo: int | None) -> int | None:
    """Release-cadence sub-score (0–100) from releases in the last 12 months."""
    if release_count_12mo is None:
        return None
    if release_count_12mo >= 12:
        return 100
    if release_count_12mo >= 6:
        return 80
    if release_count_12mo >= 4:
        return 60
    if release_count_12mo >= 2:
        return 40
    if release_count_12mo >= 1:
        return 20
    return 0


def close_speed_score(median_days: float | None) -> int:
    """Close-speed component (0–100) from median days to close."""
    if median_days is None:
        return 0
    if median_days <= 7:
        return 100
    if median_days <= 14:
        return 80
    if median_days <= 30:
        return 60
    if median_days <= 60:
        return 40
    if median_days <= 90:
        return 20
    return 0


def issue_responsiveness_score(
    closure_ratio_90d: float | None, median_days: float | None
) -> float | None:
    """Issue-responsiveness sub-score (0–100).

    0.5 × closure-ratio-90d × 100 + 0.5 × close-speed. ``None`` when the
    90-day closure ratio is missing (no closed sample gives a close
    speed of 0, not a missing score).
    """
    if closure_ratio_90d is None:
        return None
    ratio = min(max(closure_ratio_90d, 0.0), 1.0)
    return round(0.5 * ratio * 100 + 0.5 * close_speed_score(median_days), 1)


def contributor_breadth_score(
    contributors_total: int | None, top10_share: float | None
) -> float | None:
    """Contributor-breadth sub-score (0–100).

    0.5 × min(contributors / 1000, 1) × 100 + 0.5 × (1 − top-10 share) × 100.
    """
    if contributors_total is None or top10_share is None:
        return None
    breadth = 0.5 * min(contributors_total / 1000, 1.0) * 100
    spread = 0.5 * (1.0 - min(max(top10_share, 0.0), 1.0)) * 100
    return round(breadth + spread, 1)


def momentum_score(
    push_recency: int | None,
    release_cadence: int | None,
    issue_responsiveness: float | None,
    contributor_breadth: float | None,
) -> float | None:
    """Maintenance-momentum composite (0–100), fixed weights, rounded to 1 decimal.

    0.30 × push recency + 0.25 × release cadence + 0.25 × issue
    responsiveness + 0.20 × contributor breadth. ``None`` when any
    sub-score is missing — the composite is never shown alone.
    """
    if (
        push_recency is None
        or release_cadence is None
        or issue_responsiveness is None
        or contributor_breadth is None
    ):
        return None
    score = (
        W_PUSH * push_recency
        + W_RELEASE * release_cadence
        + W_ISSUE * issue_responsiveness
        + W_CONTRIBUTOR * contributor_breadth
    )
    return round(score, 1)


def is_stable_release(
    release: dict[str, object], repo: str, tag_pattern: re.Pattern[str] | None = None
) -> bool:
    """True when a release is stable: not a pre-release, not a draft.

    For microsoft/typescript the tag must also match the compiler-release
    pattern ``^v\\d`` (its latest tags include ``vscode-typescript/`` tags).
    """
    if release.get("prerelease") is True or release.get("draft") is True:
        return False
    if tag_pattern is not None:
        tag = release.get("tag_name")
        if not isinstance(tag, str) or not tag_pattern.match(tag):
            return False
    return True


def stable_releases(
    releases: list[dict[str, object]] | None, repo: str
) -> list[dict[str, object]]:
    """Stable releases only, newest first (input order is newest first)."""
    if not releases:
        return []
    pattern = re.compile(r"^v\d") if repo == "microsoft/typescript" else None
    return [r for r in releases if is_stable_release(r, repo, pattern)]


def count_releases_12mo(
    releases: list[dict[str, object]] | None,
    repo: str,
    window_start: date = WINDOW_12MO_START,
) -> int:
    """Stable releases with ``published_at`` on/after the 12-month window start."""
    count = 0
    for release in stable_releases(releases, repo):
        published = parse_github_date(_as_str(release.get("published_at")))
        if published is not None and published >= window_start:
            count += 1
    return count


def latest_stable_release(
    releases: list[dict[str, object]] | None, repo: str
) -> dict[str, object] | None:
    """Newest stable release (or ``None`` when the repo has none)."""
    stable = stable_releases(releases, repo)
    return stable[0] if stable else None
