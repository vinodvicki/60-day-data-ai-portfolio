"""Day 23 — GitHub REST API fetch + processed-data pipeline.

Fetches the 9 coverage-verified repos from the GitHub REST API
(brief §1.1, §3), writes one trimmed raw JSON per repo to ``data/raw/``,
then pools the labeled issues, applies the plan §3.1 label→category
mapping and the >=25-example rule, trains the §3.1 classifier once,
and writes the 6 frozen processed files (plan §4).

Fetch budget: ``GET /repos/{r}/issues?state=all&per_page=100&page=1..5``
only — <=5 pages/repo x 9 repos = <=45 core calls. Stop-early at 120
labeled issues/repo; a repo yielding <20 labeled issues in 5 pages is
dropped. Quota-conflict order (plan §3): check ``/rate_limit`` first
and fetch only when core ``remaining`` >= 45; on HTTP 403 with
``X-RateLimit-Remaining: 0`` stop and resume later from the per-repo
cache files — never hammer retries. Pace core calls ~1.5 s apart.
One shared ``requests.Session`` carries the quota check and every
fetch call, so the gate and the fetch draw from the same quota pool:
the VM's egress is NAT'd across several IPs with independent pools,
and a fresh connection per call could check one pool and fetch from
another (observed 2026-11-30: gate read 59, first fetch call 403).

Raw-file shape (size rule, plan §3): each raw file stores only the
fields the metrics consume — ``number`` / ``title`` / ``body``
(truncated to 2,000 chars) / ``labels`` (names only) / ``state`` /
``created_at`` / ``closed_at`` / ``comments`` / ``repo`` /
``html_url`` / ``user_login`` — and only labeled, non-PR issues.
PRs (``pull_request`` key) and unlabeled issues are dropped at fetch
time; their counts live in the fetch log in ``data_source.json``.

CLI: ``python -m src.data_pipeline --live`` (fetch + process),
``--offline`` / ``--use-cache`` (rebuild processed data from the
committed raw files with no network; never rewrites an existing
``data_source.json``).

Optional ``GITHUB_TOKEN`` env var raises the quotas (core 60 ->
5,000/hr). The token is never written to any file.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

import pandas as pd
import requests

if __package__ in (None, ""):
    # Allow running as a script: ``python3 src/data_pipeline.py ...``
    # (the module form ``python -m src.data_pipeline`` needs no fix).
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.classifier import (
    DEFAULT_TEAMS,
    build_text,
    calibration_table,
    evaluate_model,
    label_to_category,
    suggest_team,
    train_classifier,
)

BASE_URL = "https://api.github.com"
USER_AGENT = "day23-bug-report-classifier"
FETCH_DATE = "2026-11-30"
MAX_PAGES = 5
PER_PAGE = 100
STOP_EARLY_LABELED = 120
DROP_MIN_LABELED = 20
BODY_MAX_CHARS = 2000
MIN_CLASS_EXAMPLES = 25
REQUIRED_CORE_REMAINING = 45
SYNTHETIC_SEED = 42

# (canonical repo name, file slug). Canonical names only — the search API
# returns HTTP 422 on non-canonical names (brief §1.5).
REPOS: list[tuple[str, str]] = [
    ("vercel/next.js", "next"),
    ("rust-lang/rust", "rust"),
    ("kubernetes/kubernetes", "kubernetes"),
    ("pandas-dev/pandas", "pandas"),
    ("react/react", "react"),
    ("microsoft/TypeScript", "typescript"),
    ("microsoft/vscode", "vscode"),
    ("tensorflow/tensorflow", "tensorflow"),
    ("nodejs/node", "nodejs"),
]

ENDPOINTS: list[str] = [
    "GET /repos/{repo}/issues?state=all&per_page=100&page=1..5",
]

# Keys kept per issue in the trimmed raw files (plan §3).
KEPT_FIELDS: list[str] = [
    "number",
    "title",
    "body",
    "labels",
    "state",
    "created_at",
    "closed_at",
    "comments",
    "repo",
    "html_url",
    "user_login",
]


class RateLimitError(RuntimeError):
    """Raised when the core quota is exhausted mid-fetch."""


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
    """One shared session for the whole live run (check + fetch).

    The VM's egress is NAT'd across several IPs, each with its own
    quota pool — the researcher's probe saw /rate_limit readings of 0
    and 60 seconds apart, and a passing gate followed by a 403 on the
    very first fetch call. A single keep-alive session keeps the quota
    check and the fetch on the same connection (same egress IP), so a
    gate that reads >= 45 is the pool the fetch actually draws from.
    """
    session = requests.Session()
    session.headers.update(_headers())
    return session


def check_rate_limit(session: requests.Session) -> tuple[int, int]:
    """Return (core remaining, core reset epoch) from GET /rate_limit.

    This endpoint is free — it does not consume quota.
    """
    response = session.get(f"{BASE_URL}/rate_limit", timeout=30)
    response.raise_for_status()
    data = cast(dict[str, Any], response.json())
    core = cast(dict[str, Any], data["resources"]["core"])
    return int(core["remaining"]), int(core["reset"])


def trim_issue(raw: dict[str, Any], repo: str) -> dict[str, Any] | None:
    """Trim one fetched issue to the kept fields, or None to drop it.

    Drops pull requests (``pull_request`` key) and issues with no labels
    at fetch time. Body truncated to 2,000 chars; labels kept as names
    only; the ``user`` object is reduced to ``user_login``.
    """
    if "pull_request" in raw:
        return None
    labels_raw = raw.get("labels") or []
    if not labels_raw:
        return None
    user = raw.get("user") or {}
    body = raw.get("body") or ""
    return {
        "number": raw.get("number"),
        "title": raw.get("title") or "",
        "body": str(body)[:BODY_MAX_CHARS],
        "labels": [
            str(item.get("name", "")) for item in labels_raw if item.get("name")
        ],
        "state": raw.get("state"),
        "created_at": raw.get("created_at"),
        "closed_at": raw.get("closed_at"),
        "comments": raw.get("comments", 0),
        "repo": repo,
        "html_url": raw.get("html_url"),
        "user_login": user.get("login"),
    }


def fetch_repo_issues(
    repo: str,
    session: requests.Session,
    max_pages: int = MAX_PAGES,
    per_page: int = PER_PAGE,
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    """Fetch up to ``max_pages`` of issues for one repo (core budget).

    Returns (trimmed labeled issues, fetch log). Stops early once 120
    labeled issues are kept. Raises RateLimitError on a quota 403.
    """
    kept: list[dict[str, Any]] = []
    log: dict[str, int] = {
        "pages_fetched": 0,
        "items_seen": 0,
        "prs_dropped": 0,
        "unlabeled_dropped": 0,
        "labeled_kept": 0,
    }
    for page in range(1, max_pages + 1):
        params: dict[str, str | int] = {
            "state": "all",
            "per_page": per_page,
            "page": page,
        }
        response = session.get(
            f"{BASE_URL}/repos/{repo}/issues",
            params=params,
            timeout=30,
        )
        if response.status_code == 403 and (
            response.headers.get("X-RateLimit-Remaining") == "0"
        ):
            raise RateLimitError(
                f"core quota exhausted while fetching {repo} page {page}; "
                f"resume after reset epoch "
                f"{response.headers.get('X-RateLimit-Reset')}"
            )
        response.raise_for_status()
        items = cast(list[dict[str, Any]], response.json())
        log["pages_fetched"] += 1
        log["items_seen"] += len(items)
        for item in items:
            if "pull_request" in item:
                log["prs_dropped"] += 1
                continue
            trimmed = trim_issue(item, repo)
            if trimmed is None:
                log["unlabeled_dropped"] += 1
                continue
            kept.append(trimmed)
        log["labeled_kept"] = len(kept)
        if len(kept) >= STOP_EARLY_LABELED:
            break
        if page < max_pages:
            time.sleep(1.5)
    return kept, log


# --- Synthetic fallback (brief §4; seed 42; clearly-marked files only) ---

_SYNTHETIC_TEMPLATES: dict[str, list[tuple[str, str]]] = {
    "bug": [
        (
            "Crash when opening large file in editor",
            (
                "The application crashes every time I open a file larger than "
                "50 MB. The error message says out of memory and then the "
                "window closes without saving. This started after the latest "
                "update and happens on every attempt."
            ),
        ),
        (
            "Regression: login button does nothing after update",
            (
                "Clicking the login button no longer does anything. No error is "
                "shown and the page does not navigate. It worked fine in the "
                "previous release, so this looks like a regression."
            ),
        ),
        (
            "Incorrect total shown in summary view",
            (
                "The summary view shows the wrong total when more than ten "
                "items are present. The individual rows are correct but the "
                "total is off by one row, which breaks the report export."
            ),
        ),
        (
            "Error thrown on empty search query",
            (
                "Submitting an empty search query throws an unhandled "
                "exception instead of showing no results. The stack trace "
                "mentions the query parser receiving an empty string. A "
                "friendly empty state would be a much better response."
            ),
        ),
    ],
    "feature": [
        (
            "Add support for dark mode in settings",
            (
                "Please add a dark mode option to the settings page. Many users "
                "work at night and the bright theme is hard on the eyes. A "
                "simple toggle that persists across sessions would be enough."
            ),
        ),
        (
            "Add export to CSV for the report view",
            (
                "It would be useful to export the report view to CSV so the "
                "data can be analysed elsewhere. The export should include all "
                "visible columns and respect the current filters."
            ),
        ),
        (
            "Support keyboard shortcuts for common actions",
            (
                "Adding keyboard shortcuts for save, search and navigation "
                "would speed up power users. The shortcuts should be listed "
                "in the help menu and customisable if possible. Power users "
                "would use them constantly once they are documented."
            ),
        ),
    ],
    "documentation": [
        (
            "Docs missing example for configuration file",
            (
                "The documentation page for the configuration file has no "
                "example. New users cannot tell which fields are required and "
                "which are optional, so a complete example would help. A "
                "worked example with every field explained would save a lot "
                "of trial and error."
            ),
        ),
        (
            "README install steps are out of date",
            (
                "The README install steps reference an old package name and a "
                "command that no longer exists. Following them fails on a "
                "fresh machine, so the steps need updating. A fresh install "
                "following the corrected steps should work without fixes."
            ),
        ),
        (
            "API reference incorrect for pagination parameter",
            (
                "The API reference says the pagination parameter defaults to "
                "twenty, but the actual default is ten. The docs should be "
                "corrected to match the implementation. The corrected value "
                "should be verified before the docs are republished."
            ),
        ),
    ],
    "question": [
        (
            "How do I configure the timeout setting?",
            (
                "I cannot find where to configure the timeout setting. The "
                "docs mention it exists but not where it lives. Can someone "
                "point me to the right configuration option? Any pointer to "
                "the right page or setting would be appreciated."
            ),
        ),
        (
            "How do I run the tests locally?",
            (
                "What is the recommended way to run the test suite locally? I "
                "tried the command from the contributing guide and it failed "
                "with a missing dependency error. I am happy to install "
                "whatever the suite needs once I know the right command."
            ),
        ),
        (
            "Is there a way to disable notifications?",
            (
                "Is there a supported way to disable email notifications for a "
                "single project while keeping them for the rest? I could not "
                "find a per-project toggle in the settings. Thanks in advance "
                "for any pointers."
            ),
        ),
    ],
    "performance": [
        (
            "Slow startup when many extensions installed",
            (
                "Startup takes over thirty seconds when many extensions are "
                "installed. Profiling shows most of the time is spent loading "
                "extension manifests one by one instead of in parallel. "
                "Parallel loading or lazy loading would make startup faster."
            ),
        ),
        (
            "High memory usage during large import",
            (
                "Memory usage grows to several gigabytes during a large import "
                "and is never released afterwards. The import itself succeeds, "
                "but the process stays heavy until restarted. Freeing the "
                "imported data after the import finishes would fix it."
            ),
        ),
        (
            "Search is slow on repositories with many files",
            (
                "Searching a repository with tens of thousands of files takes "
                "more than ten seconds. The same search is instant on a small "
                "repository, so the index is probably not being used."
            ),
        ),
    ],
}

_SYNTHETIC_PROPORTIONS: dict[str, float] = {
    "bug": 0.55,
    "feature": 0.20,
    "documentation": 0.12,
    "question": 0.07,
    "performance": 0.06,
}

_SYNTHETIC_AREA_LABELS: dict[str, list[str]] = {
    "vercel/next.js": ["Turbopack", "App Router", "Webpack"],
    "rust-lang/rust": ["A-LLVM", "T-compiler"],
    "kubernetes/kubernetes": ["sig/scheduling", "sig/node"],
    "pandas-dev/pandas": ["Groupby", "Indexing"],
    "react/react": [],
    "microsoft/TypeScript": ["Domain: Parser", "Domain: Checker"],
    "microsoft/vscode": ["editor-core", "terminal"],
    "tensorflow/tensorflow": ["keras", "tfdata"],
    "nodejs/node": ["http", "fs"],
}

_SYNTHETIC_CATEGORY_LABELS: dict[str, str] = {
    "bug": "bug",
    "feature": "feature",
    "documentation": "Documentation",
    "question": "question",
    "performance": "Performance",
}


def synthetic_issues(
    repo: str, count: int, rng: random.Random, start_number: int = 100000
) -> list[dict[str, Any]]:
    """Generate clearly-marked synthetic tickets for one repo (seed 42).

    Template-generated text for this project only — no real issue titles
    or bodies are copied. Used only when the live API is unreachable.
    """
    categories: list[str] = []
    for category, share in _SYNTHETIC_PROPORTIONS.items():
        categories.extend([category] * round(count * share))
    while len(categories) < count:
        categories.append("bug")
    rng.shuffle(categories)
    area_labels = _SYNTHETIC_AREA_LABELS.get(repo, [])
    issues: list[dict[str, Any]] = []
    for i, category in enumerate(categories[:count]):
        title, body = rng.choice(_SYNTHETIC_TEMPLATES[category])
        labels = [_SYNTHETIC_CATEGORY_LABELS[category]]
        if area_labels and rng.random() < 0.6:
            labels.append(rng.choice(area_labels))
        issues.append(
            {
                "number": start_number + i,
                "title": title,
                "body": body,
                "labels": labels,
                "state": "open",
                "created_at": "2026-11-30T00:00:00Z",
                "closed_at": None,
                "comments": 0,
                "repo": repo,
                "html_url": f"https://github.com/{repo}/issues/{start_number + i}",
                "user_login": "synthetic",
            }
        )
    return issues


# --- Dataset build ---


def build_dataset(raw_dir: Path) -> pd.DataFrame:
    """Pool labeled issues from the raw JSONs into one DataFrame.

    Applies the §3.1 label→category mapping and the team rule. Reads
    real ``*_issues.json`` files first; a ``*_synthetic.json`` file is
    used only when no real file exists for that repo. Issues with no
    matching label are excluded (never forced into a class).
    """
    rows: list[dict[str, Any]] = []
    for repo, slug in REPOS:
        real_path = raw_dir / f"{slug}_issues.json"
        synth_path = raw_dir / f"{slug}_synthetic.json"
        path = real_path if real_path.exists() else synth_path
        if not path.exists():
            continue
        items = cast(list[dict[str, Any]], json.loads(path.read_text(encoding="utf-8")))
        for item in items:
            category = label_to_category(list(item.get("labels") or []))
            if category is None:
                continue
            rows.append(
                {
                    "repo": repo,
                    "number": item.get("number"),
                    "title": item.get("title") or "",
                    "body": item.get("body") or "",
                    "labels": "; ".join(item.get("labels") or []),
                    "category": category,
                    "team": suggest_team(repo, list(item.get("labels") or [])),
                }
            )
    return pd.DataFrame(
        rows,
        columns=["repo", "number", "title", "body", "labels", "category", "team"],
    )


def apply_min_support(
    frame: pd.DataFrame, min_n: int = MIN_CLASS_EXAMPLES
) -> tuple[pd.DataFrame, dict[str, int]]:
    """Drop categories with fewer than ``min_n`` examples (plan §3.1).

    Returns (kept frame, {dropped category: support count}).
    """
    counts = frame["category"].value_counts().to_dict()
    dropped = {cat: int(n) for cat, n in counts.items() if n < min_n}
    kept = frame[~frame["category"].isin(dropped)].reset_index(drop=True)
    return kept, dropped


def process(root: Path, data_source: dict[str, Any] | None) -> dict[str, Any]:
    """Build the 6 frozen processed files from the raw cache.

    ``data_source`` is the live fetch record when available; when None
    (offline run with no live record on disk) a cache-derived record is
    written instead. An existing live ``data_source.json`` is never
    rewritten by an offline run — the caller handles that.
    """
    from sklearn.model_selection import train_test_split

    raw_dir = root / "data" / "raw"
    processed = root / "data" / "processed"
    processed.mkdir(parents=True, exist_ok=True)

    frame = build_dataset(raw_dir)
    if frame.empty:
        raise RuntimeError("no labeled issues found in data/raw/")
    kept, dropped = apply_min_support(frame)
    if kept.empty:
        raise RuntimeError("all categories dropped by the >=25-example rule")
    final_classes = sorted(kept["category"].unique().tolist())

    train, test = train_test_split(
        kept, test_size=0.2, random_state=42, stratify=kept["category"]
    )
    train = train.reset_index(drop=True)
    test = test.reset_index(drop=True)

    train_texts = [
        build_text(str(t), str(b)) for t, b in zip(train["title"], train["body"])
    ]
    test_texts = [
        build_text(str(t), str(b)) for t, b in zip(test["title"], test["body"])
    ]
    model = train_classifier(train_texts, train["category"].tolist())
    evaluation = evaluate_model(model, test_texts, test["category"].tolist())

    vectorizer, clf = model
    test_probs = clf.predict_proba(vectorizer.transform(test_texts))
    classes = evaluation["classes"]
    predicted = [str(p) for p in clf.predict(vectorizer.transform(test_texts))]
    confidences = [
        float(test_probs[i][classes.index(p)]) for i, p in enumerate(predicted)
    ]
    correct = [p == t for p, t in zip(predicted, test["category"].tolist())]
    calibration = calibration_table(confidences, correct)
    max_gap = float(calibration["gap"].max())
    share_high = float(sum(c >= 0.80 for c in confidences) / len(confidences))
    share_low = float(sum(c < 0.50 for c in confidences) / len(confidences))

    # issues.csv — one row per training issue, with its split.
    issues_out = kept.copy()
    test_keys = {(str(r), int(n)) for r, n in zip(test["repo"], test["number"])}
    issues_out["split"] = [
        "test" if (str(r), int(n)) in test_keys else "train"
        for r, n in zip(issues_out["repo"], issues_out["number"])
    ]
    issues_out.to_csv(processed / "issues.csv", index=False)

    # metrics.csv — per-class precision/recall/F1/support + headline rows.
    metric_rows: list[dict[str, Any]] = []
    for cls in classes:
        per = evaluation["per_class"][cls]
        metric_rows.append(
            {"metric": "precision", "class": cls, "value": per["precision"]}
        )
        metric_rows.append({"metric": "recall", "class": cls, "value": per["recall"]})
        metric_rows.append({"metric": "f1", "class": cls, "value": per["f1"]})
        metric_rows.append({"metric": "support", "class": cls, "value": per["support"]})
    metric_rows.append(
        {"metric": "accuracy", "class": "overall", "value": evaluation["accuracy"]}
    )
    metric_rows.append(
        {"metric": "macro_f1", "class": "overall", "value": evaluation["macro_f1"]}
    )
    pd.DataFrame(metric_rows).to_csv(processed / "metrics.csv", index=False)

    # calibration.csv — 10 equal-width bins.
    calibration.to_csv(processed / "calibration.csv", index=False)

    # confusion_matrix.csv — rows = true class, columns = predicted class.
    matrix_frame = pd.DataFrame(evaluation["confusion_matrix"], columns=classes)
    matrix_frame.insert(0, "true_class", classes)
    matrix_frame.to_csv(processed / "confusion_matrix.csv", index=False)

    # predictions.csv — one row per held-out test issue.
    pred_rows: list[dict[str, Any]] = []
    for i, (_, row) in enumerate(test.iterrows()):
        order = test_probs[i].argsort()[::-1]
        top2 = classes[int(order[1])]
        pred_rows.append(
            {
                "repo": row["repo"],
                "number": row["number"],
                "title": row["title"],
                "true_category": row["category"],
                "predicted_category": predicted[i],
                "confidence": confidences[i],
                "top2_category": top2,
                "top2_confidence": float(test_probs[i][int(order[1])]),
                "uncertain": bool(confidences[i] < 0.50),
                "correct": bool(correct[i]),
                "team": row["team"],
            }
        )
    pd.DataFrame(pred_rows).to_csv(processed / "predictions.csv", index=False)

    per_repo_kept = {repo: int((kept["repo"] == repo).sum()) for repo, _ in REPOS}
    team_coverage = float(
        sum(
            1
            for r, t in zip(kept["repo"], kept["team"])
            if t != DEFAULT_TEAMS.get(r, "Core")
        )
        / len(kept)
    )
    result: dict[str, Any] = {
        "total_labeled": len(kept),
        "total_pooled_before_rule": len(frame),
        "per_repo_kept": per_repo_kept,
        "final_classes": final_classes,
        "dropped_classes": dropped,
        "class_support": {
            cat: int(n) for cat, n in kept["category"].value_counts().items()
        },
        "accuracy": evaluation["accuracy"],
        "macro_f1": evaluation["macro_f1"],
        "max_calibration_gap": max_gap,
        "share_confidence_ge_080": share_high,
        "share_confidence_lt_050": share_low,
        "team_coverage": team_coverage,
        "train_rows": len(train),
        "test_rows": len(test),
    }
    if data_source is not None:
        data_source.update(result)
        (processed / "data_source.json").write_text(
            json.dumps(data_source, indent=2), encoding="utf-8"
        )
    else:
        cache_record: dict[str, Any] = {
            "fetch_date": "cache (no live fetch in this run)",
            "synthetic": False,
            "seed": None,
            "endpoints": ENDPOINTS,
            "repos": [repo for repo, _ in REPOS],
            "per_repo": {},
            "dropped_repos": [],
        }
        cache_record.update(result)
        (processed / "data_source.json").write_text(
            json.dumps(cache_record, indent=2), encoding="utf-8"
        )
    return result


def run_live(root: Path) -> dict[str, Any]:
    """Fetch all 9 repos (quota-checked), then process. Returns the
    summary dict from :func:`process`.

    One shared session for the check and every fetch call, so the gate
    and the fetch draw from the same quota pool (see :func:`_session`).
    Completed repos are cached per-repo, so a 403 mid-fetch resumes
    from the cache on the next run instead of starting over.
    """
    session = _session()
    remaining, reset = check_rate_limit(session)
    reset_str = datetime.fromtimestamp(reset, tz=UTC).strftime("%Y-%m-%d %H:%M:%S UTC")
    print(f"Core quota: remaining={remaining}, reset={reset_str}")
    if remaining < REQUIRED_CORE_REMAINING:
        raise RateLimitError(
            f"core remaining {remaining} < {REQUIRED_CORE_REMAINING} needed; "
            f"wait until reset {reset_str} or set GITHUB_TOKEN"
        )
    raw_dir = root / "data" / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    per_repo_log: dict[str, dict[str, Any]] = {}
    dropped_repos: list[str] = []
    for repo, slug in REPOS:
        raw_path = raw_dir / f"{slug}_issues.json"
        if raw_path.exists():
            print(f"{repo}: raw cache exists, skipping fetch")
            items = cast(
                list[dict[str, Any]],
                json.loads(raw_path.read_text(encoding="utf-8")),
            )
            # Resumed from cache: the fetch counts for this repo were
            # measured in the earlier run and are not re-measured here,
            # so they are recorded as unknown (null), not zero.
            per_repo_log[repo] = {
                "pages_fetched": None,
                "items_seen": None,
                "prs_dropped": None,
                "unlabeled_dropped": None,
                "labeled_kept": len(items),
                "resumed_from_cache": True,
            }
            continue
        kept, log = fetch_repo_issues(repo, session)
        per_repo_log[repo] = log
        if log["labeled_kept"] < DROP_MIN_LABELED:
            dropped_repos.append(repo)
            print(
                f"{repo}: DROPPED — only {log['labeled_kept']} labeled in "
                f"{log['pages_fetched']} pages (<{DROP_MIN_LABELED}); not cached"
            )
            continue
        raw_path.write_text(json.dumps(kept, indent=2), encoding="utf-8")
        print(f"{repo}: kept {log['labeled_kept']} labeled issues")
        time.sleep(1.5)
    data_source: dict[str, Any] = {
        "fetch_date": FETCH_DATE,
        "synthetic": False,
        "seed": None,
        "endpoints": ENDPOINTS,
        "repos": [repo for repo, _ in REPOS],
        "per_repo": per_repo_log,
        "dropped_repos": dropped_repos,
        "core_remaining_before_fetch": remaining,
    }
    return process(root, data_source)


def run_synthetic(root: Path) -> dict[str, Any]:
    """Synthetic fallback (brief §4): template tickets, seed 42, to
    clearly-marked ``*_synthetic.json`` files, never overwriting real
    raws. Returns the summary dict from :func:`process`."""
    rng = random.Random(SYNTHETIC_SEED)
    raw_dir = root / "data" / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    per_repo_log: dict[str, dict[str, int]] = {}
    for repo, slug in REPOS:
        real_path = raw_dir / f"{slug}_issues.json"
        if real_path.exists():
            print(f"{repo}: real raw exists, skipping synthetic")
            continue
        issues = synthetic_issues(repo, 100, rng)
        synth_path = raw_dir / f"{slug}_synthetic.json"
        synth_path.write_text(json.dumps(issues, indent=2), encoding="utf-8")
        per_repo_log[repo] = {
            "pages_fetched": 0,
            "items_seen": 100,
            "prs_dropped": 0,
            "unlabeled_dropped": 0,
            "labeled_kept": len(issues),
        }
        print(f"{repo}: wrote {len(issues)} synthetic issues")
    data_source: dict[str, Any] = {
        "fetch_date": FETCH_DATE,
        "synthetic": True,
        "seed": SYNTHETIC_SEED,
        "endpoints": ENDPOINTS,
        "repos": [repo for repo, _ in REPOS],
        "per_repo": per_repo_log,
        "dropped_repos": [],
    }
    return process(root, data_source)


def main() -> int:
    """CLI: ``--live`` | ``--offline`` | ``--use-cache`` (+ ``--synthetic``)."""
    parser = argparse.ArgumentParser(description="Day 23 data pipeline")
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
        processed = root / "data" / "processed"
        source_path = processed / "data_source.json"
        existing = None
        if source_path.exists():
            existing = cast(
                dict[str, Any], json.loads(source_path.read_text(encoding="utf-8"))
            )
            print("offline: keeping existing data_source.json (live record)")
        summary = process(root, existing)
    print(
        f"Done: {summary['total_labeled']} labeled issues, "
        f"classes={summary['final_classes']}, "
        f"macro-F1={summary['macro_f1']:.4f}, "
        f"accuracy={summary['accuracy']:.4f}"
    )
    if summary["dropped_classes"]:
        print(f"Dropped classes (under 25 examples): {summary['dropped_classes']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
