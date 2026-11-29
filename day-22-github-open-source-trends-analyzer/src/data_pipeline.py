"""Day 22 — GitHub REST API fetch + processed-data pipeline.

Fetches the 10 coverage-verified repos from the GitHub REST API
(brief §1.1, §4), writes one raw JSON per repo per endpoint to
``data/raw/``, then computes every metric in ``plan.md`` §3.1 from the
raw cache and writes the 7 frozen processed files (plan §4).

Fetch budget: 5 core + 5 search calls per repo → 50/60 core per hour,
50 search calls at 10/min unauthenticated with >= 7 s pacing. Page 1
only for every endpoint. On HTTP 403 with ``X-RateLimit-Remaining: 0``
the fetch stops and resumes later from the per-repo cache files —
never hammering retries.

Raw-file shape (size rule, plan §3): the API payloads for releases,
issues and contributors are far larger than the 1 MB / 5 MB commit
rule allows (full release bodies alone are ~10.7 MB), so each raw file
stores only the fields the metrics consume — releases keep
``tag_name`` / ``published_at`` / ``prerelease`` / ``draft``, issues
keep ``number`` / ``created_at`` / ``closed_at`` plus the
``pull_request`` marker, contributors keep ``login`` /
``contributions``, repo metadata and search totals are stored whole.
The trimmed files are the complete provenance record for every
published number; a full payload is one ``--live`` re-fetch away.
Trimming happens at fetch time, so a clean-checkout ``--live`` run
produces the same shape.

CLI: ``python -m src.data_pipeline --live`` (fetch + process),
``--offline`` / ``--use-cache`` (rebuild processed data from the
committed raw files with no network; never rewrites an existing
``data_source.json``).

Optional ``GITHUB_TOKEN`` env var raises the quotas (core 60 → 5,000/hr,
search 10 → 30/min). The token is never written to any file.
"""

from __future__ import annotations

import argparse
import json
import random
import re
import sqlite3
import sys
import time
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any, cast

import pandas as pd
import requests

if __package__ in (None, ""):
    # Allow running as a script: ``python3 src/data_pipeline.py ...``
    # (the module form ``python -m src.data_pipeline`` needs no fix).
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.analysis import (
    FETCH_DATE,
    WINDOW_12MO_START,
    closed_non_pr_count,
    contributor_breadth_score,
    count_releases_12mo,
    days_between,
    issue_closure_rate,
    issue_responsiveness_score,
    latest_stable_release,
    median_days_to_close,
    momentum_score,
    parse_github_date,
    push_recency_score,
    release_cadence_days,
    release_cadence_score,
    repo_age_years,
    stars_per_fork,
    stars_per_year,
    top_10_share,
)

BASE_URL = "https://api.github.com"
USER_AGENT = "day22-github-trends-analyzer"
FETCH_DATE_STR = "2026-11-29"
WINDOW_90D_START_STR = "2026-08-31"
WINDOW_12MO_START_STR = "2025-11-29"
SYNTHETIC_SEED = 42

# (canonical repo name, file slug). Canonical names only — the search API
# returns HTTP 422 on non-canonical names (brief §1.5).
REPOS: list[tuple[str, str]] = [
    ("microsoft/vscode", "microsoft_vscode"),
    ("react/react", "react_react"),
    ("tensorflow/tensorflow", "tensorflow_tensorflow"),
    ("pytorch/pytorch", "pytorch_pytorch"),
    ("kubernetes/kubernetes", "kubernetes_kubernetes"),
    ("rust-lang/rust", "rust-lang_rust"),
    ("nodejs/node", "nodejs_node"),
    ("microsoft/typescript", "microsoft_typescript"),
    ("pandas-dev/pandas", "pandas-dev_pandas"),
    ("vercel/next.js", "vercel_next.js"),
]

ENDPOINTS: list[str] = [
    "GET /repos/{repo}",
    "GET /repos/{repo}/releases?per_page=100",
    "GET /repos/{repo}/contributors?per_page=1&anon=true",
    "GET /repos/{repo}/contributors?per_page=100",
    "GET /repos/{repo}/issues?state=all&per_page=100",
    "GET /search/issues?q=repo:{repo}+type:issue (total/open/closed/created>=90d/closed>=90d)",
]

RAW_SUFFIXES: list[str] = [
    "repo",
    "releases",
    "contributors_count",
    "contributors_top100",
    "issues",
    "search",
]


def project_root() -> Path:
    """Day folder root (parent of ``src/``)."""
    return Path(__file__).resolve().parent.parent


def slug_for(repo: str) -> str:
    """File slug for a canonical repo name (``react/react`` → ``react_react``)."""
    return repo.replace("/", "_")


class RateLimitExceeded(Exception):
    """Raised when the API quota is exhausted; carries the reset epoch."""

    def __init__(self, reset_epoch: int) -> None:
        super().__init__(f"GitHub rate limit exhausted; resets at epoch {reset_epoch}")
        self.reset_epoch = reset_epoch


class GitHubClient:
    """Minimal GitHub REST client with quota-aware pacing and resume support."""

    def __init__(self, token: str | None, raw_dir: Path) -> None:
        self.session = requests.Session()
        headers: dict[str, str] = {
            "Accept": "application/vnd.github+json",
            "User-Agent": USER_AGENT,
        }
        if token:
            headers["Authorization"] = f"Bearer {token}"
        self.session.headers.update(headers)
        self.raw_dir = raw_dir
        self.last_core_call = 0.0
        self.last_search_call = 0.0
        self.core_calls = 0
        self.search_calls = 0
        self.date_qualifier_ok: bool | None = None
        self.top100_shape_ok: bool | None = None

    def _pace(self, search: bool) -> None:
        """Enforce pacing: ~1 s between core calls, >= 7 s between search calls."""
        now = time.monotonic()
        if search:
            wait = 7.0 - (now - self.last_search_call)
        else:
            wait = 1.0 - (now - self.last_core_call)
        if wait > 0:
            time.sleep(wait)

    def _check_rate_limit(self, response: requests.Response) -> None:
        """Stop cleanly on a quota 403; never retry in a loop."""
        if (
            response.status_code == 403
            and response.headers.get("X-RateLimit-Remaining") == "0"
        ):
            reset = response.headers.get("X-RateLimit-Reset", "0")
            try:
                reset_epoch = int(reset)
            except ValueError:
                reset_epoch = 0
            raise RateLimitExceeded(reset_epoch)

    def get(self, path: str, search: bool = False) -> requests.Response:
        """One paced GET against the API, counting the call in its bucket."""
        self._pace(search)
        response = self.session.get(f"{BASE_URL}{path}", timeout=30)
        if search:
            self.last_search_call = time.monotonic()
            self.search_calls += 1
        else:
            self.last_core_call = time.monotonic()
            self.core_calls += 1
        self._check_rate_limit(response)
        return response


def parse_contributor_count(link_header: str | None, items: list[Any]) -> int:
    """Contributor total from the ``Link`` header ``rel="last"`` page number.

    Falls back to the number of items returned when there is no next page
    (small repos have no ``rel="last"`` link).
    """
    if link_header:
        match = re.search(r'<[^>]*[?&]page=(\d+)[^>]*>;\s*rel="last"', link_header)
        if match:
            return int(match.group(1))
    return len(items)


def trim_releases(releases: list[Any]) -> list[dict[str, Any]]:
    """Keep only the release fields the metrics consume (see module docstring)."""
    trimmed: list[dict[str, Any]] = []
    for release in releases:
        if not isinstance(release, dict):
            continue
        trimmed.append(
            {
                "tag_name": release.get("tag_name"),
                "published_at": release.get("published_at"),
                "prerelease": bool(release.get("prerelease", False)),
                "draft": bool(release.get("draft", False)),
            }
        )
    return trimmed


def trim_issues(issues: list[Any]) -> list[dict[str, Any]]:
    """Keep only the issue fields the metrics consume (see module docstring)."""
    trimmed: list[dict[str, Any]] = []
    for issue in issues:
        if not isinstance(issue, dict):
            continue
        item: dict[str, Any] = {
            "number": issue.get("number"),
            "created_at": issue.get("created_at"),
            "closed_at": issue.get("closed_at"),
        }
        if "pull_request" in issue:
            item["pull_request"] = True
        trimmed.append(item)
    return trimmed


def trim_contributors(top100: list[Any]) -> list[dict[str, Any]]:
    """Keep only the contributor fields the metrics consume (see module docstring)."""
    trimmed: list[dict[str, Any]] = []
    for contributor in top100:
        if not isinstance(contributor, dict):
            continue
        trimmed.append(
            {
                "login": contributor.get("login"),
                "contributions": contributor.get("contributions"),
            }
        )
    return trimmed


def _search_query(repo: str, qualifier: str) -> str:
    """Build a ``/search/issues`` query for one repo + qualifier."""
    return f"/search/issues?q=repo:{repo}+type:issue{qualifier}&per_page=1"


def fetch_repo(client: GitHubClient, repo: str, slug: str) -> None:
    """Fetch one repo's 5 core + 5 search calls and write its 6 raw JSONs.

    Uses the canonical ``full_name`` from the repo-metadata response in
    every later call (brief §1.5). Skips the repo entirely when all 6
    raw files already exist (resume from cache).
    """
    raw_dir = client.raw_dir
    if all((raw_dir / f"{slug}_{suffix}.json").exists() for suffix in RAW_SUFFIXES):
        print(f"  {repo}: cached, skipping")
        return
    print(f"  {repo}: fetching...")

    meta_resp = client.get(f"/repos/{repo}")
    if meta_resp.status_code != 200:
        raise RuntimeError(f"GET /repos/{repo} returned HTTP {meta_resp.status_code}")
    meta = cast(dict[str, Any], meta_resp.json())
    canonical = str(meta.get("full_name") or repo)
    (raw_dir / f"{slug}_repo.json").write_text(
        json.dumps(meta, indent=2, sort_keys=True), encoding="utf-8"
    )

    rel_resp = client.get(f"/repos/{canonical}/releases?per_page=100")
    if rel_resp.status_code != 200:
        raise RuntimeError(
            f"GET releases for {canonical} returned HTTP {rel_resp.status_code}"
        )
    releases = cast(list[Any], rel_resp.json())
    (raw_dir / f"{slug}_releases.json").write_text(
        json.dumps(trim_releases(releases), indent=2, sort_keys=True), encoding="utf-8"
    )

    count_resp = client.get(f"/repos/{canonical}/contributors?per_page=1&anon=true")
    if count_resp.status_code != 200:
        raise RuntimeError(
            f"GET contributors count for {canonical} returned HTTP {count_resp.status_code}"
        )
    count_items = cast(list[Any], count_resp.json())
    count_payload: dict[str, Any] = {
        "count": parse_contributor_count(count_resp.headers.get("Link"), count_items),
        "link_header": count_resp.headers.get("Link"),
        "first_item": count_items[0] if count_items else None,
    }
    (raw_dir / f"{slug}_contributors_count.json").write_text(
        json.dumps(count_payload, indent=2, sort_keys=True), encoding="utf-8"
    )

    top_resp = client.get(f"/repos/{canonical}/contributors?per_page=100")
    if top_resp.status_code != 200:
        raise RuntimeError(
            f"GET contributors top100 for {canonical} returned HTTP {top_resp.status_code}"
        )
    top100 = cast(list[Any], top_resp.json())
    client.top100_shape_ok = bool(
        top100
        and all(
            isinstance(item, dict) and "login" in item and "contributions" in item
            for item in top100
        )
    )
    (raw_dir / f"{slug}_contributors_top100.json").write_text(
        json.dumps(trim_contributors(top100), indent=2, sort_keys=True),
        encoding="utf-8",
    )

    issues_resp = client.get(f"/repos/{canonical}/issues?state=all&per_page=100")
    if issues_resp.status_code != 200:
        raise RuntimeError(
            f"GET issues for {canonical} returned HTTP {issues_resp.status_code}"
        )
    issues = cast(list[Any], issues_resp.json())
    (raw_dir / f"{slug}_issues.json").write_text(
        json.dumps(trim_issues(issues), indent=2, sort_keys=True), encoding="utf-8"
    )

    search_payload: dict[str, Any] = {}
    qualifiers: list[tuple[str, str]] = [
        ("total", ""),
        ("open", "+state:open"),
        ("closed", "+state:closed"),
        ("created_90d", f"+created:>={WINDOW_90D_START_STR}"),
        ("closed_90d", f"+closed:>={WINDOW_90D_START_STR}"),
    ]
    for key, qualifier in qualifiers:
        resp = client.get(_search_query(canonical, qualifier), search=True)
        if resp.status_code == 422 and key in ("created_90d", "closed_90d"):
            # Date-qualifier form not accepted — fall back per brief §1.1.
            if client.date_qualifier_ok is None:
                client.date_qualifier_ok = False
                print("  WARNING: search date qualifier 422 — using fallback")
            search_payload[key] = {"total_count": None, "fallback": True}
            continue
        if resp.status_code != 200:
            raise RuntimeError(
                f"GET search {key} for {canonical} returned HTTP {resp.status_code}"
            )
        body = cast(dict[str, Any], resp.json())
        search_payload[key] = {
            "total_count": body.get("total_count"),
            "incomplete_results": body.get("incomplete_results"),
        }
        if key == "created_90d" and client.date_qualifier_ok is None:
            client.date_qualifier_ok = True
    (raw_dir / f"{slug}_search.json").write_text(
        json.dumps(search_payload, indent=2, sort_keys=True), encoding="utf-8"
    )
    print(f"  {repo}: done")


def _load_json(path: Path) -> Any:
    """Load a JSON file."""
    return json.loads(path.read_text(encoding="utf-8"))


def _load_repo_raw(raw_dir: Path, slug: str) -> dict[str, Any]:
    """Load one repo's 6 raw files (or its labelled-synthetic file as fallback)."""
    payload: dict[str, Any] = {"synthetic": False}
    synthetic_path = raw_dir / f"{slug}_synthetic.json"
    if all((raw_dir / f"{slug}_{suffix}.json").exists() for suffix in RAW_SUFFIXES):
        payload["repo"] = _load_json(raw_dir / f"{slug}_repo.json")
        payload["releases"] = _load_json(raw_dir / f"{slug}_releases.json")
        payload["contributors_count"] = _load_json(
            raw_dir / f"{slug}_contributors_count.json"
        )
        payload["contributors_top100"] = _load_json(
            raw_dir / f"{slug}_contributors_top100.json"
        )
        payload["issues"] = _load_json(raw_dir / f"{slug}_issues.json")
        payload["search"] = _load_json(raw_dir / f"{slug}_search.json")
        return payload
    if synthetic_path.exists():
        synthetic = cast(dict[str, Any], _load_json(synthetic_path))
        payload.update(synthetic)
        payload["synthetic"] = True
        return payload
    raise FileNotFoundError(f"No raw files for repo slug {slug} in {raw_dir}")


def compute_repo_row(raw: dict[str, Any], repo: str) -> dict[str, Any]:
    """Compute every metric in plan §3.1 for one repo from its raw payloads."""
    meta = cast(dict[str, Any], raw["repo"])
    releases = cast(list[dict[str, object]], raw["releases"])
    count_payload = cast(dict[str, Any], raw["contributors_count"])
    top100 = cast(list[dict[str, Any]], raw["contributors_top100"])
    issues = cast(list[dict[str, object]], raw["issues"])
    search = cast(dict[str, Any], raw["search"])

    stars = cast(int | None, meta.get("stargazers_count"))
    forks = cast(int | None, meta.get("forks_count"))
    pushed_at = parse_github_date(cast(str | None, meta.get("pushed_at")))
    push_age = days_between(pushed_at, FETCH_DATE)

    open_issues = cast(int | None, search.get("open", {}).get("total_count"))
    closed_issues = cast(int | None, search.get("closed", {}).get("total_count"))
    total_issues: int | None = None
    if open_issues is not None and closed_issues is not None:
        total_issues = open_issues + closed_issues
    closure_rate = issue_closure_rate(closed_issues, total_issues)

    opened_90d = cast(int | None, search.get("created_90d", {}).get("total_count"))
    closed_90d = cast(int | None, search.get("closed_90d", {}).get("total_count"))
    date_fallback = bool(search.get("created_90d", {}).get("fallback", False))
    closure_ratio_90d: float | None = None
    if opened_90d is not None and closed_90d is not None:
        closure_ratio_90d = min(closed_90d / max(opened_90d, 1), 1.0)
    elif date_fallback:
        # Date-qualifier fallback (brief §1.1): use the lifetime closure rate.
        closure_ratio_90d = closure_rate

    median_close = median_days_to_close(issues)
    median_n = closed_non_pr_count(issues)

    release_count = count_releases_12mo(releases, repo, WINDOW_12MO_START)
    latest = latest_stable_release(releases, repo)
    latest_tag: str | None = None
    latest_published: str | None = None
    latest_age: float | None = None
    if latest is not None:
        latest_tag = cast(str | None, latest.get("tag_name"))
        latest_published = cast(str | None, latest.get("published_at"))
        latest_age = days_between(parse_github_date(latest_published), FETCH_DATE)

    contributors_total = cast(int | None, count_payload.get("count"))
    contributions = [
        int(item.get("contributions", 0)) for item in top100 if isinstance(item, dict)
    ]
    share = top_10_share(contributions)

    push_score = push_recency_score(push_age)
    release_score = release_cadence_score(release_count)
    issue_score = issue_responsiveness_score(closure_ratio_90d, median_close)
    breadth_score = contributor_breadth_score(contributors_total, share)
    momentum = momentum_score(push_score, release_score, issue_score, breadth_score)

    return {
        "repo": repo,
        "language": meta.get("language"),
        "stars": stars,
        "forks": forks,
        "open_issues": open_issues,
        "closed_issues": closed_issues,
        "total_issues": total_issues,
        "issue_closure_rate": closure_rate,
        "opened_last_90d": opened_90d,
        "closed_last_90d": closed_90d,
        "closure_ratio_90d": closure_ratio_90d,
        "date_qualifier_fallback": date_fallback,
        "median_days_to_close": median_close,
        "median_close_n": median_n,
        "median_close_thin": median_n < 5,
        "repo_age_years": repo_age_years(
            cast(str | None, meta.get("created_at")), FETCH_DATE
        ),
        "stars_per_year": stars_per_year(
            stars, cast(str | None, meta.get("created_at")), FETCH_DATE
        ),
        "stars_per_fork": stars_per_fork(stars, forks),
        "contributors_total": contributors_total,
        "top_10_share": share,
        "release_count_12mo": release_count,
        "release_cadence_days": release_cadence_days(release_count),
        "latest_stable_release": latest_tag,
        "latest_stable_published_at": latest_published,
        "latest_release_age_days": latest_age,
        "pushed_at": meta.get("pushed_at"),
        "push_age_days": push_age,
        "push_recency": push_score,
        "release_cadence_score": release_score,
        "issue_responsiveness": issue_score,
        "contributor_breadth": breadth_score,
        "momentum": momentum,
        "synthetic": bool(raw.get("synthetic", False)),
    }


def build_processed(root: Path) -> dict[str, Any]:
    """Build the 7 frozen processed files from the raw cache.

    Returns the ``data_source.json`` payload that was (or would be)
    written — the caller decides whether to write it, so an offline
    rebuild never clobbers a live record.
    """
    raw_dir = root / "data" / "raw"
    processed_dir = root / "data" / "processed"
    processed_dir.mkdir(parents=True, exist_ok=True)

    rows: list[dict[str, Any]] = []
    for repo, slug in REPOS:
        raw = _load_repo_raw(raw_dir, slug)
        rows.append(compute_repo_row(raw, repo))

    summary = pd.DataFrame(rows)
    summary_sorted = summary.sort_values("momentum", ascending=False)

    repo_summary = summary[
        [
            "repo",
            "language",
            "stars",
            "forks",
            "open_issues",
            "closed_issues",
            "total_issues",
            "issue_closure_rate",
            "repo_age_years",
            "stars_per_year",
            "stars_per_fork",
            "contributors_total",
            "top_10_share",
            "latest_stable_release",
            "latest_release_age_days",
            "pushed_at",
            "push_age_days",
        ]
    ].sort_values("stars", ascending=False)
    issue_activity = summary[
        [
            "repo",
            "open_issues",
            "closed_issues",
            "total_issues",
            "issue_closure_rate",
            "opened_last_90d",
            "closed_last_90d",
            "closure_ratio_90d",
            "median_days_to_close",
            "median_close_n",
            "median_close_thin",
        ]
    ].sort_values("total_issues", ascending=False)
    releases = summary[
        [
            "repo",
            "release_count_12mo",
            "release_cadence_days",
            "latest_stable_release",
            "latest_stable_published_at",
            "latest_release_age_days",
        ]
    ].sort_values("release_count_12mo", ascending=False)
    momentum = summary_sorted[
        [
            "repo",
            "momentum",
            "push_recency",
            "release_cadence_score",
            "issue_responsiveness",
            "contributor_breadth",
        ]
    ]
    top_row = summary_sorted.iloc[0]
    median_close_all = float(summary["median_days_to_close"].median())
    total_stars = int(summary["stars"].sum())
    total_releases = int(summary["release_count_12mo"].sum())
    mean_closure = float(summary["issue_closure_rate"].mean())
    stats_rows = [
        {"metric": "top_momentum_repo", "value": str(top_row["repo"])},
        {"metric": "top_momentum_score", "value": round(float(top_row["momentum"]), 1)},
        {"metric": "total_stars_10_repos", "value": total_stars},
        {
            "metric": "median_days_to_close_across_repos",
            "value": round(median_close_all, 1),
        },
        {"metric": "total_releases_12mo_10_repos", "value": total_releases},
        {"metric": "mean_issue_closure_rate", "value": round(mean_closure, 4)},
        {"metric": "repos_analysed", "value": len(summary)},
        {"metric": "fetch_date", "value": FETCH_DATE_STR},
    ]
    summary_stats = pd.DataFrame(stats_rows)

    repo_summary.to_csv(processed_dir / "repo_summary.csv", index=False)
    issue_activity.to_csv(processed_dir / "issue_activity.csv", index=False)
    releases.to_csv(processed_dir / "releases.csv", index=False)
    momentum.to_csv(processed_dir / "momentum.csv", index=False)
    summary_stats.to_csv(processed_dir / "summary_stats.csv", index=False)

    db_path = processed_dir / "github_trends.sqlite"
    if db_path.exists():
        db_path.unlink()
    conn = sqlite3.connect(db_path)
    try:
        repo_summary.to_sql("repos", conn, index=False, if_exists="replace")
        issue_activity.to_sql("issue_activity", conn, index=False, if_exists="replace")
        releases.to_sql("releases", conn, index=False, if_exists="replace")
        momentum.to_sql("momentum", conn, index=False, if_exists="replace")
    finally:
        conn.close()

    any_synthetic = bool(summary["synthetic"].any())
    date_fallback = bool(summary["date_qualifier_fallback"].any())
    data_source: dict[str, Any] = {
        "source": "synthetic-fallback" if any_synthetic else "live",
        "synthetic": any_synthetic,
        "seed": SYNTHETIC_SEED if any_synthetic else None,
        "fetch_date": FETCH_DATE_STR,
        "reference_date": FETCH_DATE_STR,
        "window_90d_start": WINDOW_90D_START_STR,
        "window_12mo_start": WINDOW_12MO_START_STR,
        "repos": [repo for repo, _ in REPOS],
        "endpoints": ENDPOINTS,
        "rate_limits": {
            "core_limit_per_hour_unauthenticated": 60,
            "search_limit_per_minute_unauthenticated": 10,
        },
        "date_qualifier_verified": not date_fallback,
        "date_qualifier_fallback": date_fallback,
        "contributors_top100_shape": "login + contributions array (page 1)",
        "generated_at": datetime.now(UTC).isoformat(),
    }
    return data_source


def generate_synthetic_repo(
    repo: str, slug: str, seed: int = SYNTHETIC_SEED
) -> dict[str, Any]:
    """Labelled-synthetic raw payloads for one repo (seed 42).

    Used ONLY when the GitHub API is unreachable at build time. Values
    are plausible (brief §4: stars 10k–250k, contributors 500–9,000,
    releases 5–100/yr) and the payloads match the real raw schema.
    Written to ``data/raw/<slug>_synthetic.json`` only — never over real raws.
    """
    rng = random.Random(seed + hash(slug) % 1000)
    stars = rng.randint(10_000, 250_000)
    forks = max(1, int(stars * rng.uniform(0.1, 0.4)))
    contributors = rng.randint(500, 9_000)
    created_year = rng.randint(2008, 2020)
    releases_12mo = rng.randint(5, 40)
    releases: list[dict[str, Any]] = []
    for i in range(releases_12mo + rng.randint(20, 60)):
        month = rng.randint(1, 12)
        year = 2026 if i < releases_12mo else rng.randint(2024, 2025)
        releases.append(
            {
                "tag_name": f"v{year - 2000}.{month}.{i % 10}",
                "published_at": f"{year}-{month:02d}-{rng.randint(1, 28):02d}T10:00:00Z",
                "prerelease": False,
                "draft": False,
            }
        )
    issues: list[dict[str, Any]] = []
    for i in range(100):
        created = date(2026, rng.randint(1, 11), rng.randint(1, 28))
        closed = rng.random() < 0.7
        item: dict[str, Any] = {
            "number": 1000 + i,
            "created_at": f"{created.isoformat()}T10:00:00Z",
            "closed_at": None,
        }
        if closed:
            close_day = created.toordinal() + rng.randint(1, 60)
            item["closed_at"] = f"{date.fromordinal(close_day).isoformat()}T10:00:00Z"
        if rng.random() < 0.3:
            item["pull_request"] = {"url": "https://api.github.com/synthetic-pr"}
        issues.append(item)
    top100: list[dict[str, Any]] = [
        {"login": f"contributor-{i}", "contributions": rng.randint(50, 5000)}
        for i in range(100)
    ]
    top100.sort(key=lambda item: int(item["contributions"]), reverse=True)
    opened_90d = rng.randint(500, 5000)
    return {
        "repo": {
            "full_name": repo,
            "language": rng.choice(
                ["Python", "JavaScript", "Go", "Rust", "TypeScript"]
            ),
            "stargazers_count": stars,
            "forks_count": forks,
            "open_issues_count": rng.randint(500, 20000),
            "pushed_at": "2026-11-28T10:00:00Z",
            "created_at": f"{created_year}-01-15T10:00:00Z",
            "license": {"spdx_id": "MIT"},
            "archived": False,
            "default_branch": "main",
        },
        "releases": releases,
        "contributors_count": {
            "count": contributors,
            "link_header": None,
            "first_item": top100[0],
        },
        "contributors_top100": top100,
        "issues": issues,
        "search": {
            "total": {
                "total_count": rng.randint(10000, 100000),
                "incomplete_results": False,
            },
            "open": {
                "total_count": rng.randint(500, 20000),
                "incomplete_results": False,
            },
            "closed": {
                "total_count": rng.randint(8000, 80000),
                "incomplete_results": False,
            },
            "created_90d": {"total_count": opened_90d, "incomplete_results": False},
            "closed_90d": {
                "total_count": int(opened_90d * rng.uniform(0.7, 1.0)),
                "incomplete_results": False,
            },
        },
    }


def write_synthetic_fallback(root: Path) -> None:
    """Write labelled-synthetic raws for all 10 repos (API unreachable only)."""
    raw_dir = root / "data" / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    for repo, slug in REPOS:
        path = raw_dir / f"{slug}_synthetic.json"
        if not path.exists():
            payload = generate_synthetic_repo(repo, slug)
            path.write_text(
                json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8"
            )
    print("Synthetic fallback written (seed 42). Labelled in data_source.json.")


def fetch_live(root: Path, token: str | None) -> dict[str, Any]:
    """Run the live fetch for all 10 repos, then build processed data."""
    raw_dir = root / "data" / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    client = GitHubClient(token, raw_dir)
    for repo, slug in REPOS:
        fetch_repo(client, repo, slug)
    data_source = build_processed(root)
    data_source["fetch_calls"] = {
        "core": client.core_calls,
        "search": client.search_calls,
    }
    data_source["date_qualifier_verified"] = bool(client.date_qualifier_ok)
    data_source["contributors_top100_verified"] = bool(client.top100_shape_ok)
    (root / "data" / "processed" / "data_source.json").write_text(
        json.dumps(data_source, indent=2, sort_keys=True), encoding="utf-8"
    )
    return data_source


def main(argv: list[str] | None = None) -> int:
    """CLI entry point: ``--live`` fetches; ``--offline``/``--use-cache`` replays."""
    parser = argparse.ArgumentParser(description="Day 22 GitHub trends pipeline")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "--live", action="store_true", help="Fetch live from the GitHub API"
    )
    group.add_argument(
        "--offline", action="store_true", help="Rebuild from raw cache, no network"
    )
    group.add_argument("--use-cache", action="store_true", help="Alias for --offline")
    parser.add_argument("--root", type=Path, default=None, help="Day folder root")
    args = parser.parse_args(argv)
    root = args.root or project_root()
    processed_dir = root / "data" / "processed"
    processed_dir.mkdir(parents=True, exist_ok=True)

    if args.live:
        import os

        token = os.environ.get("GITHUB_TOKEN") or None
        try:
            data_source = fetch_live(root, token)
        except (
            requests.exceptions.ConnectionError,
            requests.exceptions.Timeout,
        ) as exc:
            print(
                f"API unreachable ({exc}); using labelled-synthetic fallback (seed 42)."
            )
            write_synthetic_fallback(root)
            data_source = build_processed(root)
            data_source["source"] = "synthetic-fallback"
            (processed_dir / "data_source.json").write_text(
                json.dumps(data_source, indent=2, sort_keys=True), encoding="utf-8"
            )
        print(f"Live fetch complete: {data_source.get('fetch_calls', 'synthetic')}")
        return 0

    # Offline / use-cache: rebuild processed data, never clobber data_source.json.
    data_source = build_processed(root)
    data_source_path = processed_dir / "data_source.json"
    if not data_source_path.exists():
        data_source["source"] = "offline-cache"
        data_source_path.write_text(
            json.dumps(data_source, indent=2, sort_keys=True), encoding="utf-8"
        )
        print(
            "Offline rebuild complete; data_source.json written (no live record existed)."
        )
    else:
        print("Offline rebuild complete; existing data_source.json left untouched.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
