"""Day 24 — GitHub REST API fetch + processed-data pipeline.

Fetches the frozen 17 items (9 languages + 8 frameworks, plan §3)
from the GitHub REST API: 17 flagship metadata calls + 17 releases
calls (core budget, 34 calls) and 51 search count calls (one per item
per year, 2023–2025). Writes one trimmed raw JSON per item to
``data/raw/`` plus ``data/raw/search_counts.json``, then builds the 5
frozen processed CSVs (plan §4) and ``data/data_source.json``.

Quota order (plan §3, brief §1.2): check ``GET /rate_limit`` first and
fetch only when core ``remaining`` >= 40 (the budget is 34 core calls);
core calls paced ~1.5 s apart, search calls >= 7 s apart (10/min);
on HTTP 429 back off 60 s; on a core 403 with
``X-RateLimit-Remaining: 0`` stop and resume after ``X-RateLimit-Reset``
from the per-item cache files — never hammer retries. One shared
``requests.Session`` carries the quota check and every fetch call, so
the gate and the fetch draw from the same quota pool (Day 23 lesson:
the VM's egress is NAT'd across several IPs with independent pools).
Optional ``GITHUB_TOKEN`` env var raises the quotas; it is never
written to any file.

Flagship skip rule (plan §0, §3): a flagship returning 404 is recorded,
the redirect target from the API response is tried once (requests
follows redirects automatically — a 200 on a different ``full_name``
is recorded as ``redirected``), and if still unresolved that item's
health indicators are dropped and its momentum is reported as not
computed with the reason — never imputed, never substituted with a
different repo without a plan change. The item's new-repo counts still
stand. NO minimum-support rule applies to items (plan §0): all 17
items are retained unconditionally.

CLI: ``python -m src.data_pipeline --live`` (fetch + process),
``--offline`` / ``--use-cache`` (rebuild processed data from the
committed raw files with no network; never rewrites an existing
``data_source.json``), ``--synthetic`` (seed-42 fallback to
clearly-marked ``*_synthetic.json`` files, only when the live API is
unreachable — never overwriting real raws).
"""

from __future__ import annotations

import argparse
import json
import math
import os
import random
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

from src.clustering import (
    FEATURE_COLUMNS,
    N_CLUSTERS,
    Z_COLUMN_NAMES,
    assign_cluster_labels,
    build_features,
    run_kmeans,
    standardize,
)
from src.indicators import (
    cagr,
    clip_growth,
    cohort_share,
    issues_per_1k_stars,
    min_max_norm,
    momentum_score,
    recency_band,
    recency_score,
    yoy_growth,
)
from src.nlp import build_corpus, corpus_size, term_type, top_terms

BASE_URL = "https://api.github.com"
USER_AGENT = "day24-software-adoption-trend-dashboard"
FETCH_DATE = "2026-12-01"
REFERENCE_DATE = date(2026, 12, 1)
WINDOW_START = date(2025, 12, 1)
YEARS: list[int] = [2023, 2024, 2025]
BODY_MAX_CHARS = 2000
REQUIRED_CORE_REMAINING = 40
CORE_PACE_SECONDS = 1.5
SEARCH_PACE_SECONDS = 7.0
SYNTHETIC_SEED = 42

# Frozen scope (plan §3): item, group, search qualifier, flagship repo.
# C# must be URL-encoded as ``language:c%23`` — requests encodes the
# ``#`` when the qualifier is passed as a query parameter.
ITEMS: list[dict[str, str]] = [
    {
        "item": "JavaScript",
        "group": "language",
        "qualifier": "language:javascript",
        "repo": "nodejs/node",
        "slug": "javascript",
    },
    {
        "item": "Python",
        "group": "language",
        "qualifier": "language:python",
        "repo": "python/cpython",
        "slug": "python",
    },
    {
        "item": "TypeScript",
        "group": "language",
        "qualifier": "language:typescript",
        "repo": "microsoft/TypeScript",
        "slug": "typescript",
    },
    {
        "item": "Java",
        "group": "language",
        "qualifier": "language:java",
        "repo": "openjdk/jdk",
        "slug": "java",
    },
    {
        "item": "C#",
        "group": "language",
        "qualifier": "language:c#",
        "repo": "dotnet/runtime",
        "slug": "csharp",
    },
    {
        "item": "Go",
        "group": "language",
        "qualifier": "language:go",
        "repo": "golang/go",
        "slug": "go",
    },
    {
        "item": "Kotlin",
        "group": "language",
        "qualifier": "language:kotlin",
        "repo": "JetBrains/kotlin",
        "slug": "kotlin",
    },
    {
        "item": "Rust",
        "group": "language",
        "qualifier": "language:rust",
        "repo": "rust-lang/rust",
        "slug": "rust",
    },
    {
        "item": "Swift",
        "group": "language",
        "qualifier": "language:swift",
        "repo": "swiftlang/swift",
        "slug": "swift",
    },
    {
        "item": "React",
        "group": "framework",
        "qualifier": "topic:react",
        "repo": "react/react",
        "slug": "react",
    },
    {
        "item": "Next.js",
        "group": "framework",
        "qualifier": "topic:nextjs",
        "repo": "vercel/next.js",
        "slug": "nextjs",
    },
    {
        "item": "Spring Boot",
        "group": "framework",
        "qualifier": "topic:spring-boot",
        "repo": "spring-projects/spring-boot",
        "slug": "spring-boot",
    },
    {
        "item": "Flask",
        "group": "framework",
        "qualifier": "topic:flask",
        "repo": "pallets/flask",
        "slug": "flask",
    },
    {
        "item": "Django",
        "group": "framework",
        "qualifier": "topic:django",
        "repo": "django/django",
        "slug": "django",
    },
    {
        "item": "Laravel",
        "group": "framework",
        "qualifier": "topic:laravel",
        "repo": "laravel/laravel",
        "slug": "laravel",
    },
    {
        "item": "Angular",
        "group": "framework",
        "qualifier": "topic:angular",
        "repo": "angular/angular",
        "slug": "angular",
    },
    {
        "item": "Vue",
        "group": "framework",
        "qualifier": "topic:vue",
        "repo": "vuejs/vue",
        "slug": "vue",
    },
]

ITEM_BY_SLUG: dict[str, dict[str, str]] = {item["slug"]: item for item in ITEMS}

ENDPOINTS: list[str] = [
    "GET /rate_limit",
    "GET /repos/{owner}/{repo}",
    "GET /repos/{owner}/{repo}/releases?per_page=100",
    "GET /search/repositories?q={qualifier}+created:{year}-01-01..{year}-12-31&per_page=1",
]

# Keys kept per flagship in the trimmed raw files (plan §3).
KEPT_FIELDS: list[str] = [
    "full_name",
    "description",
    "topics",
    "stargazers_count",
    "forks_count",
    "open_issues_count",
    "pushed_at",
    "language",
    "archived",
    "html_url",
    "owner_login",
]


class RateLimitError(RuntimeError):
    """Raised when the GitHub quota is exhausted mid-fetch."""


def project_root() -> Path:
    """Day folder root (parent of ``src/``)."""
    return Path(__file__).resolve().parent.parent


def _headers() -> dict[str, str]:
    """Request headers; GITHUB_TOKEN is a fallback only, never logged."""
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": USER_AGENT,
    }
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def _session() -> requests.Session:
    """One shared session for the whole live run (check + fetch)."""
    session = requests.Session()
    session.headers.update(_headers())
    return session


def check_rate_limit(session: requests.Session) -> dict[str, Any]:
    """Return the core + search quota state from GET /rate_limit (free)."""
    response = session.get(f"{BASE_URL}/rate_limit", timeout=30)
    response.raise_for_status()
    data = cast(dict[str, Any], response.json())
    resources = cast(dict[str, Any], data["resources"])
    return {
        "core": {
            "limit": int(resources["core"]["limit"]),
            "remaining": int(resources["core"]["remaining"]),
            "reset": int(resources["core"]["reset"]),
        },
        "search": {
            "limit": int(resources["search"]["limit"]),
            "remaining": int(resources["search"]["remaining"]),
            "reset": int(resources["search"]["reset"]),
        },
    }


def _raise_if_quota_exhausted(response: requests.Response, what: str) -> None:
    """Raise RateLimitError on a quota 403 (remaining 0), else re-raise."""
    if response.status_code == 403 and (
        response.headers.get("X-RateLimit-Remaining") == "0"
    ):
        raise RateLimitError(
            f"quota exhausted while fetching {what}; resume after reset "
            f"epoch {response.headers.get('X-RateLimit-Reset')}"
        )
    response.raise_for_status()


def trim_flagship(raw: dict[str, Any]) -> dict[str, Any]:
    """Trim one fetched flagship repo to the kept fields (plan §3).

    The full ``owner`` object is reduced to ``owner_login``; everything
    else not listed in KEPT_FIELDS is dropped at fetch time.
    """
    owner = raw.get("owner") or {}
    trimmed: dict[str, Any] = {
        "full_name": raw.get("full_name"),
        "description": raw.get("description"),
        "topics": list(raw.get("topics") or []),
        "stargazers_count": raw.get("stargazers_count"),
        "forks_count": raw.get("forks_count"),
        "open_issues_count": raw.get("open_issues_count"),
        "pushed_at": raw.get("pushed_at"),
        "language": raw.get("language"),
        "archived": raw.get("archived"),
        "html_url": raw.get("html_url"),
        "owner_login": owner.get("login"),
    }
    return trimmed


def trim_release(raw: dict[str, Any]) -> dict[str, Any]:
    """Trim one release: body truncated to 2,000 chars (plan §3)."""
    body = raw.get("body") or ""
    return {
        "tag_name": raw.get("tag_name"),
        "name": raw.get("name"),
        "published_at": raw.get("published_at"),
        "body": str(body)[:BODY_MAX_CHARS],
        "draft": bool(raw.get("draft")),
        "prerelease": bool(raw.get("prerelease")),
    }


def fetch_flagship(
    repo: str, session: requests.Session
) -> tuple[dict[str, Any] | None, list[dict[str, Any]], str]:
    """Fetch one flagship's metadata + releases.

    Returns (trimmed metadata with a ``releases`` list, or None when
    unresolved, releases list, status). Status is ``verified`` when the
    returned ``full_name`` matches the requested repo, ``redirected``
    when GitHub followed a rename to a different repo, and
    ``unresolved — health indicators dropped`` on a 404.
    """
    response = session.get(f"{BASE_URL}/repos/{repo}", timeout=30)
    if response.status_code == 404:
        return None, [], "unresolved — health indicators dropped"
    _raise_if_quota_exhausted(response, repo)
    raw = cast(dict[str, Any], response.json())
    trimmed = trim_flagship(raw)
    status = (
        "verified"
        if str(raw.get("full_name", "")).lower() == repo.lower()
        else "redirected"
    )
    releases_response = session.get(
        f"{BASE_URL}/repos/{repo}/releases",
        params={"per_page": 100},
        timeout=30,
    )
    _raise_if_quota_exhausted(releases_response, f"{repo} releases")
    releases_raw = cast(list[dict[str, Any]], releases_response.json())
    releases = [trim_release(item) for item in releases_raw]
    trimmed["releases"] = releases
    trimmed["releases_returned"] = len(releases_raw)
    return trimmed, releases, status


def fetch_search_count(
    qualifier: str, year: int, session: requests.Session
) -> dict[str, Any]:
    """Fetch one ``total_count`` for an item/year window (search bucket).

    Always ``per_page=1`` — counts only, never pages beyond the first.
    On HTTP 429, backs off 60 s and retries once (plan §3).
    """
    query = f"{qualifier} created:{year}-01-01..{year}-12-31"
    params: dict[str, Any] = {"q": query, "per_page": 1}
    attempts = 0
    while True:
        attempts += 1
        response = session.get(
            f"{BASE_URL}/search/repositories", params=params, timeout=30
        )
        if response.status_code == 429 and attempts < 3:
            print(f"search 429 for {query}; backing off 60 s (attempt {attempts})")
            time.sleep(60)
            continue
        if response.status_code == 403 and (
            response.headers.get("X-RateLimit-Remaining") == "0"
        ):
            raise RateLimitError(
                f"search quota exhausted for {query}; resume after reset "
                f"epoch {response.headers.get('X-RateLimit-Reset')}"
            )
        response.raise_for_status()
        data = cast(dict[str, Any], response.json())
        return {
            "query": query,
            "total_count": int(data["total_count"]),
            "incomplete_results": bool(data.get("incomplete_results")),
            "fetched_at": datetime.now(tz=UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        }


def _parse_date(value: str | None) -> date | None:
    """Parse an ISO-8601 timestamp to a calendar date, or None."""
    if not value:
        return None
    try:
        return datetime.fromisoformat(value).date()
    except ValueError:
        return None


def days_since_push(pushed_at: str | None) -> int | None:
    """Whole days between the pushed calendar date and 2026-12-01.

    A push on the reference date itself is 0 days. A push after the
    reference date (impossible for a 2026-12-01 fetch, but guarded)
    clamps to 0 rather than going negative.
    """
    pushed = _parse_date(pushed_at)
    if pushed is None:
        return None
    return max(0, (REFERENCE_DATE - pushed).days)


def releases_in_window(releases: list[dict[str, Any]]) -> tuple[int, bool]:
    """Count non-draft, non-prerelease releases in [2025-12-01, 2026-12-01].

    Returns (count, lower_bound). The count is a lower bound only when
    exactly 100 releases were returned AND the oldest returned release
    is still inside the window — then more releases may exist beyond
    the first page (the plan's core budget forbids paging further).
    """
    in_window = 0
    oldest_in_page: date | None = None
    for release in releases:
        if release.get("draft") or release.get("prerelease"):
            continue
        published = _parse_date(release.get("published_at"))
        if published is None:
            continue
        if oldest_in_page is None or published < oldest_in_page:
            oldest_in_page = published
        if WINDOW_START <= published <= REFERENCE_DATE:
            in_window += 1
    lower_bound = len(releases) == 100 and (
        oldest_in_page is not None and oldest_in_page >= WINDOW_START
    )
    return in_window, lower_bound


# --- Processed-data build (from the committed raw files) ---


def build_processed(raw_dir: Path, processed_dir: Path) -> dict[str, Any]:
    """Build the 5 frozen processed CSVs from the raw cache.

    Reads ``data/raw/search_counts.json`` + the 17 ``<slug>_meta.json``
    files (real files first; a ``<slug>_synthetic.json`` is used only
    when no real file exists for that item). Writes exactly the 5 CSVs
    of plan §4 — nothing else — and returns a summary dict. The build
    is deterministic: fixed item order and fixed float formatting, so
    an offline rebuild reproduces the files byte-identically.
    """
    processed_dir.mkdir(parents=True, exist_ok=True)
    counts_path = raw_dir / "search_counts.json"
    if not counts_path.exists():
        raise RuntimeError("missing data/raw/search_counts.json — run --live first")
    search_records = cast(
        list[dict[str, Any]], json.loads(counts_path.read_text(encoding="utf-8"))
    )
    counts_by_key: dict[tuple[str, int], int] = {}
    fetched_at_by_key: dict[tuple[str, int], str] = {}
    query_by_key: dict[tuple[str, int], str] = {}
    for record in search_records:
        query = str(record["query"])
        qualifier, _, window = query.partition(" created:")
        year = int(window.split("-")[0])
        item = next(
            (entry["item"] for entry in ITEMS if entry["qualifier"] == qualifier),
            None,
        )
        if item is None:
            continue
        counts_by_key[(item, year)] = int(record["total_count"])
        fetched_at_by_key[(item, year)] = str(record.get("fetched_at", ""))
        query_by_key[(item, year)] = query

    meta_by_item: dict[str, dict[str, Any]] = {}
    for entry in ITEMS:
        slug = entry["slug"]
        real_path = raw_dir / f"{slug}_meta.json"
        synth_path = raw_dir / f"{slug}_synthetic.json"
        path = real_path if real_path.exists() else synth_path
        if not path.exists():
            raise RuntimeError(f"missing raw file for {entry['item']}: {path.name}")
        meta_by_item[entry["item"]] = cast(
            dict[str, Any], json.loads(path.read_text(encoding="utf-8"))
        )

    # --- new_repo_counts.csv: 51 rows, one per item x year. ---
    count_rows: list[dict[str, Any]] = []
    for entry in ITEMS:
        for year in YEARS:
            key = (entry["item"], year)
            if key not in counts_by_key:
                raise RuntimeError(f"missing search count for {entry['item']} {year}")
            count_rows.append(
                {
                    "item": entry["item"],
                    "group": entry["group"],
                    "year": year,
                    "new_repos": counts_by_key[key],
                    "query": query_by_key[key],
                    "fetched_at": fetched_at_by_key[key],
                }
            )
    pd.DataFrame(count_rows).to_csv(processed_dir / "new_repo_counts.csv", index=False)

    # --- Cohort shares, computed at build time from the FETCHED counts
    # (plan §12 item 5: never copy the brief's printed total/shares). ---
    shares: dict[tuple[str, int], float] = {}
    for group in ("language", "framework"):
        group_items = [e["item"] for e in ITEMS if e["group"] == group]
        for year in YEARS:
            year_counts = {item: counts_by_key[(item, year)] for item in group_items}
            for item, share in cohort_share(year_counts).items():
                shares[(item, year)] = share

    # --- flagship_health.csv + momentum components. ---
    health_rows: list[dict[str, Any]] = []
    momentum_components: dict[str, dict[str, float | None]] = {}
    momentum_reasons: dict[str, str] = {}
    for entry in ITEMS:
        item = entry["item"]
        meta = meta_by_item[item]
        status = str(meta.get("flagship_status", "verified"))
        releases = cast(list[dict[str, Any]], meta.get("releases") or [])
        if status.startswith("unresolved"):
            days = None
            releases_365: int | None = None
            lower_bound = False
            ips = None
            health_rows.append(
                {
                    "item": item,
                    "group": entry["group"],
                    "flagship_repo": entry["repo"],
                    "stars": "",
                    "forks": "",
                    "open_issues": "",
                    "issues_per_1k_stars": "",
                    "pushed_at": "",
                    "days_since_push": "",
                    "recency_band": "unknown",
                    "releases_365": "",
                    "releases_365_lower_bound": False,
                    "flagship_status": status,
                }
            )
            momentum_reasons[item] = "flagship unresolved — health indicators dropped"
            momentum_components[item] = {
                "growth_norm": None,
                "scale_norm": None,
                "cadence_norm": None,
                "recency": None,
            }
            continue
        stars = meta.get("stargazers_count")
        forks = meta.get("forks_count")
        issues = meta.get("open_issues_count")
        pushed_at = meta.get("pushed_at")
        days = days_since_push(pushed_at)
        releases_365, lower_bound = releases_in_window(releases)
        ips = issues_per_1k_stars(issues, stars)
        health_rows.append(
            {
                "item": item,
                "group": entry["group"],
                "flagship_repo": meta.get("full_name") or entry["repo"],
                "stars": stars,
                "forks": forks,
                "open_issues": issues,
                "issues_per_1k_stars": ips,
                "pushed_at": pushed_at,
                "days_since_push": days,
                "recency_band": recency_band(days),
                "releases_365": releases_365,
                "releases_365_lower_bound": lower_bound,
                "flagship_status": status,
            }
        )
        momentum_components[item] = {
            "growth_norm": None,  # filled below, after group normalisation
            "scale_norm": None,
            "cadence_norm": None,
            "recency": recency_score(days),
        }
        # Stash raw component values for normalisation.
        momentum_components[item]["_growth_raw"] = clip_growth(
            yoy_growth(counts_by_key[(item, 2025)], counts_by_key[(item, 2024)])
        )
        momentum_components[item]["_scale_raw"] = math.log10(
            counts_by_key[(item, 2025)]
        )
        momentum_components[item]["_cadence_raw"] = float(releases_365)

    # --- indicators.csv: YoY, CAGR, shares, momentum (within-group). ---
    indicator_rows: list[dict[str, Any]] = []
    momentum_values: dict[str, float | None] = {}
    for group in ("language", "framework"):
        group_items = [e["item"] for e in ITEMS if e["group"] == group]
        growth_norm = min_max_norm(
            {item: momentum_components[item].get("_growth_raw") for item in group_items}
        )
        scale_norm = min_max_norm(
            {item: momentum_components[item].get("_scale_raw") for item in group_items}
        )
        cadence_norm = min_max_norm(
            {
                item: momentum_components[item].get("_cadence_raw")
                for item in group_items
            }
        )
        for item in group_items:
            components = {
                "growth_norm": growth_norm[item],
                "scale_norm": scale_norm[item],
                "cadence_norm": cadence_norm[item],
                "recency": momentum_components[item]["recency"],
            }
            score = momentum_score(components)
            momentum_values[item] = score
            if score is None and item not in momentum_reasons:
                missing = [k for k, v in components.items() if v is None]
                momentum_reasons[item] = f"missing momentum component(s): {missing}"
    ranked: dict[str, dict[str, int | None]] = {}
    for group in ("language", "framework"):
        group_items = [e["item"] for e in ITEMS if e["group"] == group]
        scored = sorted(
            (item for item in group_items if momentum_values[item] is not None),
            key=lambda item: cast(float, momentum_values[item]),
            reverse=True,
        )
        for rank, item in enumerate(scored, start=1):
            ranked.setdefault(item, {})["rank"] = rank
    for entry in ITEMS:
        item = entry["item"]
        n_2023 = counts_by_key[(item, 2023)]
        n_2024 = counts_by_key[(item, 2024)]
        n_2025 = counts_by_key[(item, 2025)]
        score = momentum_values[item]
        indicator_rows.append(
            {
                "item": item,
                "group": entry["group"],
                "n_2023": n_2023,
                "n_2024": n_2024,
                "n_2025": n_2025,
                "yoy_2024": yoy_growth(n_2024, n_2023),
                "yoy_2025": yoy_growth(n_2025, n_2024),
                "cagr_3y": cagr(n_2023, n_2025),
                "share_2023": shares[(item, 2023)],
                "share_2024": shares[(item, 2024)],
                "share_2025": shares[(item, 2025)],
                "momentum": None if score is None else round(score, 1),
                "momentum_rank_within_group": ranked.get(item, {}).get("rank"),
            }
        )
    indicators_frame = pd.DataFrame(indicator_rows)
    indicators_frame.to_csv(
        processed_dir / "indicators.csv", index=False, float_format="%.6f"
    )

    health_frame = pd.DataFrame(health_rows)
    health_frame.to_csv(
        processed_dir / "flagship_health.csv", index=False, float_format="%.6f"
    )

    # --- clusters.csv: k-means k=3 on the 7 standardised features. ---
    features = build_features(indicators_frame, health_frame)
    cluster_rows: list[dict[str, Any]] = []
    silhouette: float = float("nan")
    label_map: dict[int, str] = {}
    if len(features) >= N_CLUSTERS:
        labels, silhouette, centroids = run_kmeans(features)
        label_map = assign_cluster_labels(centroids)
        scaled = standardize(features)
        label_by_item = dict(zip(features.index.tolist(), labels.tolist()))
        for entry in ITEMS:
            item = entry["item"]
            if item in label_by_item:
                cluster_id = int(label_by_item[item])
                row: dict[str, Any] = {
                    "item": item,
                    "group": entry["group"],
                    "cluster": cluster_id,
                    "cluster_label": label_map[cluster_id],
                    "silhouette_score": silhouette,
                }
                for column in scaled.columns:
                    row[Z_COLUMN_NAMES[str(column)]] = float(scaled.loc[item, column])
                cluster_rows.append(row)
            else:
                row = {
                    "item": item,
                    "group": entry["group"],
                    "cluster": "",
                    "cluster_label": "not clustered — flagship unresolved",
                    "silhouette_score": silhouette,
                }
                for column in scaled.columns:
                    row[Z_COLUMN_NAMES[str(column)]] = ""
                cluster_rows.append(row)
    else:
        for entry in ITEMS:
            row = {
                "item": entry["item"],
                "group": entry["group"],
                "cluster": "",
                "cluster_label": "not clustered — too few complete items",
                "silhouette_score": "",
            }
            for column in FEATURE_COLUMNS:
                row[Z_COLUMN_NAMES[column]] = ""
            cluster_rows.append(row)
    pd.DataFrame(cluster_rows).to_csv(
        processed_dir / "clusters.csv", index=False, float_format="%.6f"
    )

    # --- nlp_terms.csv: top 10 terms per item + top 15 overall. ---
    nlp_rows: list[dict[str, Any]] = []
    all_documents: list[str] = []
    for entry in ITEMS:
        item = entry["item"]
        meta = meta_by_item[item]
        releases = cast(list[dict[str, Any]], meta.get("releases") or [])
        documents = build_corpus(
            meta.get("description"),
            cast(list[str], meta.get("topics") or []),
            releases,
        )
        all_documents.extend(documents)
        n_docs, n_tokens = corpus_size(documents)
        for term, count in top_terms(documents, n=10):
            nlp_rows.append(
                {
                    "item": item,
                    "group": entry["group"],
                    "term": term,
                    "term_type": term_type(term),
                    "count": count,
                    "corpus_documents": n_docs,
                    "corpus_tokens": n_tokens,
                }
            )
    total_docs, total_tokens = corpus_size(all_documents)
    for term, count in top_terms(all_documents, n=15):
        nlp_rows.append(
            {
                "item": "ALL",
                "group": "all",
                "term": term,
                "term_type": term_type(term),
                "count": count,
                "corpus_documents": total_docs,
                "corpus_tokens": total_tokens,
            }
        )
    pd.DataFrame(nlp_rows).to_csv(processed_dir / "nlp_terms.csv", index=False)

    # --- new_repo_counts.csv was written above without float formatting;
    # rewrite nothing: counts are integers, so the file is already exact.
    summary: dict[str, Any] = {
        "item_count": len(ITEMS),
        "count_rows": len(count_rows),
        "unresolved_flagships": [
            item for item in momentum_reasons if "unresolved" in momentum_reasons[item]
        ],
        "momentum_not_computed": momentum_reasons,
        "silhouette_score": None if math.isnan(silhouette) else silhouette,
        "cluster_labels": {str(k): v for k, v in label_map.items()},
    }
    return summary


# --- Synthetic fallback (brief §4; seed 42; clearly-marked files only) ---

# Probed 2025 magnitudes (brief §1.3) used as calibration anchors only.
_SYNTHETIC_ANCHORS: dict[str, tuple[int, float, float]] = {
    # item: (2025 anchor count, min YoY growth, max YoY growth)
    "JavaScript": (7_322_585, 0.05, 0.20),
    "Python": (6_865_435, 0.25, 0.75),
    "TypeScript": (4_500_458, 0.50, 1.05),
    "Java": (2_630_674, 0.00, 0.10),
    "C#": (1_080_086, 0.00, 0.10),
    "Go": (389_466, 0.00, 0.15),
    "Kotlin": (355_777, 0.00, 0.15),
    "Rust": (243_503, 0.00, 0.20),
    "Swift": (152_988, 0.00, 0.15),
    "React": (65_704, 0.00, 0.20),
    "Next.js": (35_361, 0.05, 0.35),
    "Spring Boot": (13_765, 0.00, 0.15),
    "Flask": (12_056, 0.00, 0.10),
    "Django": (8_364, 0.00, 0.10),
    "Laravel": (6_748, 0.00, 0.10),
    "Angular": (5_887, -0.05, 0.05),
    "Vue": (4_322, 0.00, 0.10),
}

_SYNTHETIC_RELEASE_TEXTS: list[str] = [
    "Performance improvements across the board and better error messages for common mistakes.",
    "Security hardening for the default configuration and updated documentation for new users.",
    "New experimental API for streaming results with improved type safety and clearer diagnostics.",
    "Faster startup through lazy loading of optional modules and reduced memory use on large inputs.",
    "Bug fixes for edge cases in the parser and improved compatibility with recent platform releases.",
]


def _synthetic_counts(rng: random.Random) -> dict[tuple[str, int], int]:
    """Seed-42 synthetic new-repo counts, internally consistent.

    2025 anchors jittered ±5% around the probed magnitudes; 2024/2023
    derived backwards from growth rates drawn from the probed ranges,
    so shares sum to 100% and CAGR matches the three yearly counts.
    """
    counts: dict[tuple[str, int], int] = {}
    for entry in ITEMS:
        anchor, g_min, g_max = _SYNTHETIC_ANCHORS[entry["item"]]
        n_2025 = int(anchor * rng.uniform(0.95, 1.05))
        g_2025 = rng.uniform(g_min, g_max)
        g_2024 = rng.uniform(g_min, g_max)
        n_2024 = int(n_2025 / (1.0 + g_2025))
        n_2023 = int(n_2024 / (1.0 + g_2024))
        counts[(entry["item"], 2025)] = n_2025
        counts[(entry["item"], 2024)] = n_2024
        counts[(entry["item"], 2023)] = n_2023
    return counts


def run_synthetic(root: Path) -> dict[str, Any]:
    """Synthetic fallback (brief §4): seed-42 template data to clearly-
    marked ``*_synthetic.json`` files, never overwriting real raws."""
    rng = random.Random(SYNTHETIC_SEED)
    raw_dir = root / "data" / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    counts = _synthetic_counts(rng)
    search_records: list[dict[str, Any]] = []
    for entry in ITEMS:
        for year in YEARS:
            query = f"{entry['qualifier']} created:{year}-01-01..{year}-12-31"
            search_records.append(
                {
                    "query": query,
                    "total_count": counts[(entry["item"], year)],
                    "incomplete_results": False,
                    "fetched_at": f"{FETCH_DATE}T00:00:00Z",
                }
            )
    per_item_log: dict[str, dict[str, Any]] = {}
    for entry in ITEMS:
        real_path = raw_dir / f"{entry['slug']}_meta.json"
        if real_path.exists():
            print(f"{entry['item']}: real raw exists, skipping synthetic")
            continue
        stars = int(rng.uniform(20_000, 260_000))
        forks = int(stars * rng.uniform(0.2, 0.6))
        issues = int(stars * rng.uniform(0.005, 0.12))
        pushed = date(2026, rng.randint(10, 12), rng.randint(1, 28))
        n_releases = rng.randint(4, 40)
        releases: list[dict[str, Any]] = []
        for i in range(n_releases):
            published = date(2026, rng.randint(1, 12), rng.randint(1, 28))
            releases.append(
                {
                    "tag_name": f"v1.{i}.0",
                    "name": f"Release 1.{i}.0",
                    "published_at": published.strftime("%Y-%m-%dT00:00:00Z"),
                    "body": rng.choice(_SYNTHETIC_RELEASE_TEXTS),
                    "draft": False,
                    "prerelease": False,
                }
            )
        meta: dict[str, Any] = {
            "full_name": entry["repo"],
            "description": f"Synthetic placeholder description for {entry['item']}.",
            "topics": [entry["slug"]],
            "stargazers_count": stars,
            "forks_count": forks,
            "open_issues_count": issues,
            "pushed_at": pushed.strftime("%Y-%m-%dT00:00:00Z"),
            "language": entry["item"],
            "archived": False,
            "html_url": f"https://github.com/{entry['repo']}",
            "owner_login": entry["repo"].split("/")[0],
            "releases": releases,
            "releases_returned": len(releases),
            "flagship_status": "verified",
            "synthetic": True,
        }
        synth_path = raw_dir / f"{entry['slug']}_synthetic.json"
        synth_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
        per_item_log[entry["item"]] = {
            "stars": stars,
            "forks": forks,
            "open_issues": issues,
            "releases": len(releases),
            "synthetic": True,
        }
        print(f"{entry['item']}: wrote synthetic meta ({stars:,} stars)")
    if (raw_dir / "search_counts.json").exists():
        # A real counts file already exists: keep it — synthetic counts
        # must never overwrite real fetched counts.
        print("synthetic: keeping existing real search_counts.json")
    else:
        (raw_dir / "search_counts.json").write_text(
            json.dumps(search_records, indent=2), encoding="utf-8"
        )
    summary = build_processed(raw_dir, root / "data" / "processed")
    data_source: dict[str, Any] = {
        "fetch_date": FETCH_DATE,
        "synthetic": True,
        "seed": SYNTHETIC_SEED,
        "endpoints": ENDPOINTS,
        "items": [entry["item"] for entry in ITEMS],
        "per_item": per_item_log,
        "quota_before": None,
        "quota_after": None,
    }
    data_source.update(summary)
    (root / "data" / "data_source.json").write_text(
        json.dumps(data_source, indent=2), encoding="utf-8"
    )
    return summary


# --- Live fetch ---


def run_live(root: Path) -> dict[str, Any]:
    """Fetch all 17 items (quota-checked), then process.

    Completed items are cached per-item, so a 403 mid-fetch resumes
    from the cache on the next run instead of starting over.
    """
    session = _session()
    quota_before = check_rate_limit(session)
    core_remaining = quota_before["core"]["remaining"]
    reset = quota_before["core"]["reset"]
    reset_str = datetime.fromtimestamp(reset, tz=UTC).strftime("%Y-%m-%d %H:%M:%S UTC")
    print(
        f"Core quota: remaining={core_remaining}, reset={reset_str}; "
        f"search remaining={quota_before['search']['remaining']}"
    )
    if core_remaining < REQUIRED_CORE_REMAINING:
        raise RateLimitError(
            f"core remaining {core_remaining} < {REQUIRED_CORE_REMAINING} needed; "
            f"wait until reset {reset_str} or set GITHUB_TOKEN"
        )
    raw_dir = root / "data" / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    per_item_log: dict[str, dict[str, Any]] = {}
    for entry in ITEMS:
        raw_path = raw_dir / f"{entry['slug']}_meta.json"
        if raw_path.exists():
            print(f"{entry['item']}: raw cache exists, skipping fetch")
            per_item_log[entry["item"]] = {
                "resumed_from_cache": True,
                "flagship_status": None,
                "releases_returned": None,
            }
            continue
        meta, _releases, status = fetch_flagship(entry["repo"], session)
        if meta is None:
            # Unresolved flagship: counts still stand; health indicators
            # are dropped and momentum is not computed (plan §0).
            meta = {
                "full_name": entry["repo"],
                "description": None,
                "topics": [],
                "stargazers_count": None,
                "forks_count": None,
                "open_issues_count": None,
                "pushed_at": None,
                "language": None,
                "archived": None,
                "html_url": f"https://github.com/{entry['repo']}",
                "owner_login": entry["repo"].split("/")[0],
                "releases": [],
                "releases_returned": 0,
                "flagship_status": status,
            }
            print(f"{entry['item']}: {status}")
        else:
            meta["flagship_status"] = status
            print(
                f"{entry['item']}: {status} — "
                f"{meta['stargazers_count']:,} stars, "
                f"{len(meta['releases'])} releases returned"
            )
        raw_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
        per_item_log[entry["item"]] = {
            "resumed_from_cache": False,
            "flagship_status": status,
            "releases_returned": len(meta["releases"]),
        }
        time.sleep(CORE_PACE_SECONDS)

    # Search counts: resume from the committed cache when present.
    counts_path = raw_dir / "search_counts.json"
    existing_records: list[dict[str, Any]] = []
    if counts_path.exists():
        existing_records = cast(
            list[dict[str, Any]], json.loads(counts_path.read_text(encoding="utf-8"))
        )
    done_queries = {str(record["query"]) for record in existing_records}
    search_records = list(existing_records)
    for entry in ITEMS:
        for year in YEARS:
            query = f"{entry['qualifier']} created:{year}-01-01..{year}-12-31"
            if query in done_queries:
                print(f"{entry['item']} {year}: count cached, skipping")
                continue
            record = fetch_search_count(entry["qualifier"], year, session)
            search_records.append(record)
            print(f"{entry['item']} {year}: {record['total_count']:,} new repos")
            counts_path.write_text(
                json.dumps(search_records, indent=2), encoding="utf-8"
            )
            time.sleep(SEARCH_PACE_SECONDS)

    quota_after = check_rate_limit(session)
    summary = build_processed(raw_dir, root / "data" / "processed")
    data_source: dict[str, Any] = {
        "fetch_date": FETCH_DATE,
        "synthetic": False,
        "seed": None,
        "endpoints": ENDPOINTS,
        "items": [entry["item"] for entry in ITEMS],
        "per_item": per_item_log,
        "quota_before": quota_before,
        "quota_after": quota_after,
    }
    data_source.update(summary)
    (root / "data" / "data_source.json").write_text(
        json.dumps(data_source, indent=2), encoding="utf-8"
    )
    return summary


def run_offline(root: Path) -> dict[str, Any]:
    """Rebuild the 5 processed CSVs from the committed raws, no network.

    Never rewrites an existing ``data/data_source.json`` (Days 2/6
    lesson); if none exists at all, a cache-derived record is written.
    """
    raw_dir = root / "data" / "raw"
    processed_dir = root / "data" / "processed"
    summary = build_processed(raw_dir, processed_dir)
    source_path = root / "data" / "data_source.json"
    if source_path.exists():
        print("offline: keeping existing data_source.json (live record)")
    else:
        cache_record: dict[str, Any] = {
            "fetch_date": "cache (no live fetch in this run)",
            "synthetic": False,
            "seed": None,
            "endpoints": ENDPOINTS,
            "items": [entry["item"] for entry in ITEMS],
            "per_item": {},
            "quota_before": None,
            "quota_after": None,
        }
        cache_record.update(summary)
        source_path.write_text(json.dumps(cache_record, indent=2), encoding="utf-8")
        print("offline: wrote cache-derived data_source.json (no live record found)")
    return summary


def main() -> int:
    """CLI: ``--live`` | ``--offline`` | ``--use-cache`` | ``--synthetic``."""
    parser = argparse.ArgumentParser(description="Day 24 data pipeline")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--live", action="store_true", help="fetch + process")
    group.add_argument(
        "--offline", action="store_true", help="rebuild from raw cache, no network"
    )
    group.add_argument("--use-cache", action="store_true", help="alias for --offline")
    group.add_argument(
        "--synthetic",
        action="store_true",
        help="synthetic fallback only (seed 42, marked files)",
    )
    args = parser.parse_args()
    root = project_root()
    if args.live:
        try:
            summary = run_live(root)
        except RateLimitError as exc:
            print(f"BLOCKED: {exc}")
            return 2
    elif args.synthetic:
        summary = run_synthetic(root)
    else:
        summary = run_offline(root)
    silhouette = summary.get("silhouette_score")
    silhouette_text = (
        f"{silhouette:.4f}" if isinstance(silhouette, float) else str(silhouette)
    )
    print(
        f"Done: {summary['count_rows']} count rows, "
        f"silhouette={silhouette_text}, "
        f"unresolved flagships={summary['unresolved_flagships']}, "
        f"momentum not computed={summary['momentum_not_computed']}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
