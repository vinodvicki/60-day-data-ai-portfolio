"""Fetch one Jobicy snapshot and build the 9 processed tables.

Universe: every page of ``GET https://jobicy.com/api/jobs?count=100&
industry=data-science`` following ``nextCursor`` sequentially, one
pass, one retry on 429/5xx/network error (plan section 2.2). The raw
snapshot is gitignored by exact path and SHA-256 pinned in
``data/data_source.json``; ``--offline`` rebuilds from the pinned cache
and never touches the network or ``data_source.json``.

Job listings data: Jobicy (https://jobicy.com) via its public Jobs API
(https://jobicy.com/jobs-rss-feed). Listings are a dated historical
snapshot and may be expired — check Jobicy for current status.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import statistics
import sys
import time
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pandas as pd
import requests

try:
    from src.lexicon import (
        LexiconEntry,
        ProfileEntry,
        extract_mentions,
        load_lexicon,
        load_reference_profile,
        strip_html,
    )
    from src.metrics import (
        API_FIELDS,
        build_cooccurrence,
        build_data_quality,
        build_gap_briefing,
        build_geo_summary,
        build_role_summary,
        build_salary_summary,
        build_skill_summary,
        normalize_geo_tokens,
        salary_flags,
    )
    from src.roles import classify_title
except ImportError:  # pragma: no cover - bare-import fallback
    from lexicon import (  # type: ignore[no-redef]
        LexiconEntry,
        ProfileEntry,
        extract_mentions,
        load_lexicon,
        load_reference_profile,
        strip_html,
    )
    from metrics import (  # type: ignore[no-redef]
        API_FIELDS,
        build_cooccurrence,
        build_data_quality,
        build_gap_briefing,
        build_geo_summary,
        build_role_summary,
        build_salary_summary,
        build_skill_summary,
        normalize_geo_tokens,
        salary_flags,
    )
    from roles import classify_title  # type: ignore[no-redef]

ENDPOINT = "https://jobicy.com/api/jobs"
QUERY_PARAMS: dict[str, Any] = {"count": 100, "industry": "data-science"}
USER_AGENT = (
    "60-day-data-ai-portfolio Day55 job-market snapshot " "(github.com/vinodvicki)"
)
ATTRIBUTION = (
    "Job listings data: Jobicy (https://jobicy.com) via its public "
    "Jobs API (https://jobicy.com/jobs-rss-feed). Listings are a dated "
    "historical snapshot and may be expired — check Jobicy for "
    "current status."
)
LICENCE_SUMMARY = (
    "Jobicy public Jobs API fair-use terms permit storing, caching, "
    "processing, redistributing and AI-analysing listings to extract "
    "skills, with Jobicy credited and per-listing links to the "
    "original Jobicy URL; listings must not be presented as own "
    "postings. Rate limit 30 requests/second/IP, at most one "
    "automated pass per hour, follow Retry-After on HTTP 429."
)
LEVEL_GROUPS: dict[str, str] = {
    "Senior": "Senior",
    "Director": "Director",
    "Any": "Any",
    "Entry-Level, Junior": "Entry-Level/Junior",
}
TABLE_NAMES: list[str] = [
    "postings",
    "posting_skills",
    "role_summary",
    "skill_summary",
    "skill_cooccurrence",
    "geo_summary",
    "salary_summary",
    "gap_briefing",
    "data_quality",
]
_FLOAT6_COLUMNS = {
    "share_of_universe",
    "share_ci_low",
    "share_ci_high",
    "salary_disclosure_rate",
    "disclosure_ci_low",
    "disclosure_ci_high",
    "share",
    "ci_low",
    "ci_high",
    "jaccard",
    "analyst_family_share",
    "analyst_family_ci_low",
    "analyst_family_ci_high",
    "data_scientist_share",
    "data_scientist_ci_low",
    "data_scientist_ci_high",
    "pooled_share",
}
_MONEY_COLUMNS = {
    "median_midpoint",
    "q1_midpoint",
    "q3_midpoint",
    "iqr_midpoint",
    "min_midpoint",
    "max_midpoint",
    "median_min",
    "median_max",
}


class FetchError(RuntimeError):
    """Raised when the single snapshot pass cannot complete."""


def _request_page(
    session: Any,
    params: dict[str, Any],
    sleep_fn: Callable[[float], None],
) -> dict[str, Any]:
    """GET one page with exactly one retry on 429/5xx/network error."""
    last_error = ""
    for attempt in range(2):
        try:
            response = session.get(
                ENDPOINT,
                params=params,
                headers={"User-Agent": USER_AGENT},
                timeout=30,
            )
        except Exception as exc:  # network error: retry once
            last_error = f"network error: {exc}"
            if attempt == 0:
                sleep_fn(5.0)
                continue
            raise FetchError(last_error) from exc
        status = int(response.status_code)
        if status == 200:
            payload = response.json()
            if not isinstance(payload, dict) or payload.get("success") is not True:
                raise FetchError("malformed envelope: success is not true")
            jobs = payload.get("jobs")
            if not isinstance(jobs, list) or not all(
                isinstance(job, dict) for job in jobs
            ):
                raise FetchError("malformed envelope: jobs is not a list of objects")
            return payload
        last_error = f"HTTP {status}"
        if status == 429 or status >= 500:
            if attempt == 0:
                retry_after = response.headers.get("Retry-After")
                wait = 5.0
                if retry_after is not None:
                    try:
                        wait = min(float(retry_after), 120.0)
                    except ValueError:
                        wait = 5.0
                sleep_fn(wait)
                continue
            raise FetchError(f"{last_error} after one retry")
        raise FetchError(last_error)
    raise FetchError(last_error)  # pragma: no cover


def fetch_snapshot(
    session: Any | None = None,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> dict[str, Any]:
    """One sequential cursor pass over the locked universe query."""
    client = session if session is not None else requests.Session()
    pages: list[dict[str, Any]] = []
    params: dict[str, Any] = dict(QUERY_PARAMS)
    for _page in range(10):  # safety stop: max 10 pages
        payload = _request_page(client, params, sleep_fn)
        pages.append(payload)
        cursor = payload.get("nextCursor")
        if not payload.get("hasMore") or not cursor:
            break
        params = {**QUERY_PARAMS, "cursor": cursor}
    else:  # pragma: no cover - safety stop
        raise FetchError("exceeded 10 pages; stopping")
    retrieved = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {
        "retrieved_at_utc": retrieved,
        "request_query": dict(QUERY_PARAMS),
        "page_count": len(pages),
        "pages": pages,
    }


def load_raw_snapshot(path: Path) -> dict[str, Any]:
    """Load a cached raw snapshot JSON object."""
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("pages"), list):
        raise TypeError(f"raw snapshot at {path} is malformed")
    return data


def _as_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, list):
        return ";".join(str(item) for item in value)
    return str(value)


def _as_number(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _format_date(value: Any) -> str:
    text = _as_text(value).strip()
    if not text:
        return ""
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return ""
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _is_complete(value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, list):
        return len(value) > 0
    if isinstance(value, str):
        return bool(value.strip())
    return True


def build_postings(
    jobs: list[dict[str, Any]], lexicon: list[LexiconEntry]
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    """Apply funnel S0-S3; return (postings, posting_skills, info)."""
    s0 = len(jobs)
    seen_ids: set[Any] = set()
    unique_jobs: list[dict[str, Any]] = []
    s1_dropped = 0
    for job in jobs:
        job_id = job.get("id")
        if job_id is not None and job_id in seen_ids:
            s1_dropped += 1
            continue
        if job_id is not None:
            seen_ids.add(job_id)
        unique_jobs.append(job)
    completeness = {
        field: sum(1 for job in unique_jobs if _is_complete(job.get(field)))
        for field in API_FIELDS
    }

    excluded_title = 0
    excluded_description = 0
    excluded_short = 0
    rows: list[dict[str, Any]] = []
    skill_rows: list[dict[str, Any]] = []
    mentions_by_posting: dict[Any, dict[str, bool]] = {}
    for job in unique_jobs:
        title = _as_text(job.get("jobTitle")).strip()
        description = strip_html(_as_text(job.get("jobDescription")))
        if not title:
            excluded_title += 1
        if not description:
            excluded_description += 1
        if not title or not description:
            continue
        match = classify_title(title)
        geo_raw = _as_text(job.get("jobGeo")).strip()
        tokens = sorted(normalize_geo_tokens(geo_raw))
        level_raw = _as_text(job.get("jobLevel")).strip()
        job_type = job.get("jobType")
        type_list = (
            [str(item) for item in job_type]
            if isinstance(job_type, list)
            else ([str(job_type)] if job_type else [])
        )
        salary_min = _as_number(job.get("salaryMin"))
        salary_max = _as_number(job.get("salaryMax"))
        disclosed, complete = salary_flags(salary_min, salary_max)
        in_denominator = len(description) >= 200
        if not in_denominator:
            excluded_short += 1
        posting_id = job.get("id")
        rows.append(
            {
                "posting_id": posting_id,
                "title": title,
                "company": _as_text(job.get("companyName")).strip(),
                "role": match.role,
                "title_role_matches": ";".join(match.matches),
                "is_analyst_family": match.is_analyst_family,
                "geo_raw": geo_raw,
                "geo_tokens": ";".join(tokens),
                "geo_token_count": len(tokens),
                "level_raw": level_raw,
                "level_group": LEVEL_GROUPS.get(level_raw, "Other/Unknown"),
                "type_raw": ";".join(type_list),
                "type_group": type_list[0] if type_list else "Unknown",
                "pub_date_utc": _format_date(job.get("pubDate")),
                "expiry_date_utc": _format_date(job.get("expiryDate")),
                "salary_min": salary_min,
                "salary_max": salary_max,
                "salary_currency": _as_text(job.get("salaryCurrency")).strip().upper(),
                "salary_period": _as_text(job.get("salaryPeriod")).strip().lower(),
                "salary_disclosed": disclosed,
                "salary_complete": complete,
                "description_chars": len(description),
                "in_skill_denominator": in_denominator,
                "duplicate_title_company": False,
                "url": _as_text(job.get("url")).strip(),
            }
        )
        if in_denominator:
            mentions = extract_mentions(description, lexicon)
            mentions_by_posting[posting_id] = mentions
            for entry in lexicon:
                skill_rows.append(
                    {
                        "posting_id": posting_id,
                        "role": match.role,
                        "is_analyst_family": match.is_analyst_family,
                        "skill_order": entry.skill_order,
                        "skill": entry.skill,
                        "category": entry.category,
                        "mentioned": 1 if mentions[entry.skill] else 0,
                    }
                )

    # Duplicate normalised (title, company) pairs: flagged, kept.
    pair_counts: dict[tuple[str, str], int] = {}
    for row in rows:
        pair = (
            " ".join(str(row["title"]).lower().split()),
            " ".join(str(row["company"]).lower().split()),
        )
        pair_counts[pair] = pair_counts.get(pair, 0) + 1
    duplicate_postings = 0
    for row in rows:
        pair = (
            " ".join(str(row["title"]).lower().split()),
            " ".join(str(row["company"]).lower().split()),
        )
        if pair_counts[pair] > 1:
            row["duplicate_title_company"] = True
            duplicate_postings += 1

    rows.sort(
        key=lambda row: (
            row["pub_date_utc"] == "",
            row["pub_date_utc"],
            _id_sort_key(row["posting_id"]),
        )
    )
    skill_rows.sort(
        key=lambda row: (_id_sort_key(row["posting_id"]), row["skill_order"])
    )
    postings = pd.DataFrame(rows)
    posting_skills = pd.DataFrame(skill_rows)

    sensitivity = _collapsed_sensitivity(rows, mentions_by_posting, lexicon)
    chars = [int(row["description_chars"]) for row in rows]
    pub_dates = [str(row["pub_date_utc"]) for row in rows if row["pub_date_utc"]]
    median_chars = statistics.median(chars) if chars else 0
    info: dict[str, Any] = {
        "s0": s0,
        "s1_dropped": s1_dropped,
        "excluded_missing_title": excluded_title,
        "excluded_missing_description": excluded_description,
        "s2": len(rows),
        "excluded_short": excluded_short,
        "s3": len(rows) - excluded_short,
        "unique_ids": len(seen_ids),
        "unique_title_company_pairs": len(pair_counts),
        "duplicate_title_company_postings": duplicate_postings,
        "multi_role_titles": sum(
            1 for row in rows if ";" in str(row["title_role_matches"])
        ),
        "completeness": completeness,
        "salary_disclosed": sum(1 for row in rows if row["salary_disclosed"]),
        "salary_complete": sum(1 for row in rows if row["salary_complete"]),
        "description_chars_min": min(chars) if chars else 0,
        "description_chars_median": (
            int(median_chars) if float(median_chars).is_integer() else median_chars
        ),
        "description_chars_max": max(chars) if chars else 0,
        "pub_date_min": min(pub_dates) if pub_dates else "",
        "pub_date_max": max(pub_dates) if pub_dates else "",
        "sensitivity": sensitivity,
    }
    return postings, posting_skills, info


def _id_sort_key(value: Any) -> tuple[int, float, str]:
    number = _as_number(value)
    if number is not None:
        return (0, number, "")
    return (1, 0.0, str(value))


def _collapsed_sensitivity(
    rows: list[dict[str, Any]],
    mentions_by_posting: dict[Any, dict[str, bool]],
    lexicon: list[LexiconEntry],
) -> float:
    """Max |share diff| across universe skills with dup pairs collapsed."""
    denominator_rows = [row for row in rows if row["in_skill_denominator"]]
    if not denominator_rows:
        return 0.0
    best: dict[tuple[str, str], dict[str, Any]] = {}
    kept: list[dict[str, Any]] = []
    for row in denominator_rows:
        if not row["duplicate_title_company"]:
            kept.append(row)
            continue
        pair = (
            " ".join(str(row["title"]).lower().split()),
            " ".join(str(row["company"]).lower().split()),
        )
        current = best.get(pair)
        candidate_key = (
            str(row["pub_date_utc"]) or "9999",
            _id_sort_key(row["posting_id"]),
        )
        if current is None:
            best[pair] = row
        else:
            current_key = (
                str(current["pub_date_utc"]) or "9999",
                _id_sort_key(current["posting_id"]),
            )
            if candidate_key < current_key:
                best[pair] = row
    kept.extend(best.values())
    if len(kept) == len(denominator_rows):
        return 0.0
    max_diff = 0.0
    for entry in lexicon:
        full_share = sum(
            1
            for row in denominator_rows
            if mentions_by_posting[row["posting_id"]][entry.skill]
        ) / len(denominator_rows)
        collapsed_share = sum(
            1 for row in kept if mentions_by_posting[row["posting_id"]][entry.skill]
        ) / len(kept)
        max_diff = max(max_diff, abs(full_share - collapsed_share))
    return max_diff


def build_all_tables(
    jobs: list[dict[str, Any]],
    lexicon: list[LexiconEntry],
    profile: list[ProfileEntry],
) -> tuple[dict[str, pd.DataFrame], dict[str, Any]]:
    """Build all 9 processed tables plus funnel/quality info."""
    postings, posting_skills, info = build_postings(jobs, lexicon)
    skill_summary = build_skill_summary(postings, posting_skills, lexicon)
    tables = {
        "postings": postings,
        "posting_skills": posting_skills,
        "role_summary": build_role_summary(postings),
        "skill_summary": skill_summary,
        "skill_cooccurrence": build_cooccurrence(posting_skills, lexicon),
        "geo_summary": build_geo_summary(postings),
        "salary_summary": build_salary_summary(postings),
        "gap_briefing": build_gap_briefing(skill_summary, lexicon, profile),
        "data_quality": build_data_quality(info),
    }
    return tables, info


def _format_value(column: str, value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, float):
        if math.isnan(value):
            return ""
        if column in _FLOAT6_COLUMNS:
            return f"{value:.6f}"
        if column in _MONEY_COLUMNS:
            return f"{value:.2f}"
        return str(int(value)) if value.is_integer() else repr(value)
    return str(value)


def write_tables(tables: dict[str, pd.DataFrame], processed_dir: Path) -> None:
    """Write the 9 tables with fixed formatting, UTF-8, LF endings."""
    processed_dir.mkdir(parents=True, exist_ok=True)
    for name in TABLE_NAMES:
        frame = tables[name]
        path = processed_dir / f"{name}.csv"
        with path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle, lineterminator="\n")
            writer.writerow(list(frame.columns))
            for record in frame.to_dict("records"):
                writer.writerow(
                    [_format_value(column, record[column]) for column in frame.columns]
                )


def _serialise_snapshot(snapshot: dict[str, Any]) -> bytes:
    text = json.dumps(snapshot, indent=2, sort_keys=True) + "\n"
    return text.encode("utf-8")


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _write_data_source(
    root: Path,
    snapshot: dict[str, Any],
    raw_bytes: bytes,
    info: dict[str, Any],
) -> None:
    pages = snapshot["pages"]
    first = pages[0] if pages else {}
    retrieved = str(snapshot["retrieved_at_utc"])
    payload = {
        "dataset": "Jobicy Data Science & Analytics postings snapshot",
        "source": "Jobicy public Jobs API",
        "documentation_url": "https://jobicy.com/jobs-rss-feed",
        "endpoint": ENDPOINT,
        "query_params": dict(QUERY_PARAMS),
        "retrieved_at_utc": retrieved,
        "snapshot_date_utc": retrieved[:10],
        "api_version": first.get("apiVersion"),
        "friendly_notice": first.get("friendlyNotice"),
        "page_count": snapshot["page_count"],
        "raw_records_s0": info["s0"],
        "analysis_n_s2": info["s2"],
        "skill_denominator_n_s3": info["s3"],
        "pub_date_min_utc": info["pub_date_min"],
        "pub_date_max_utc": info["pub_date_max"],
        "raw_path": "data/raw/jobicy_snapshot.json",
        "raw_bytes": len(raw_bytes),
        "raw_sha256": _sha256(raw_bytes),
        "licence_terms_summary": LICENCE_SUMMARY,
        "attribution": ATTRIBUTION,
        "synthetic": False,
    }
    path = root / "data" / "data_source.json"
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )


def _jobs_from_snapshot(snapshot: dict[str, Any]) -> list[dict[str, Any]]:
    jobs: list[dict[str, Any]] = []
    for page in snapshot["pages"]:
        jobs.extend(page.get("jobs", []))
    return jobs


def main(argv: list[str] | None = None) -> int:
    """CLI per plan section 5 (offline/fetch/new-snapshot guard)."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", "--use-cache", action="store_true")
    parser.add_argument("--fetch", action="store_true")
    parser.add_argument("--accept-new-snapshot", action="store_true")
    parser.add_argument("--root", type=Path, default=None)
    args = parser.parse_args(argv)
    root = args.root or Path(__file__).resolve().parent.parent
    raw_path = root / "data" / "raw" / "jobicy_snapshot.json"
    source_path = root / "data" / "data_source.json"
    lexicon = load_lexicon(root / "data" / "lexicon.csv")
    profile = load_reference_profile(root / "data" / "reference_profile.csv", lexicon)
    pin: str | None = None
    if source_path.exists():
        pin = json.loads(source_path.read_text(encoding="utf-8")).get("raw_sha256")

    snapshot: dict[str, Any] | None = None
    raw_bytes: bytes | None = None
    fetched = False
    if args.offline:
        if not raw_path.exists():
            print("offline: raw cache absent; cannot rebuild", file=sys.stderr)
            return 2
        raw_bytes = raw_path.read_bytes()
        if pin is not None and _sha256(raw_bytes) != pin:
            print(
                "offline: raw hash does not match data_source.json pin", file=sys.stderr
            )
            return 2
        snapshot = load_raw_snapshot(raw_path)
    elif args.fetch or not raw_path.exists():
        fetched = True
    else:
        raw_bytes = raw_path.read_bytes()
        if pin is not None and _sha256(raw_bytes) != pin:
            fetched = True  # default: fetch once; guard below applies
        else:
            snapshot = load_raw_snapshot(raw_path)

    if fetched:
        try:
            snapshot = fetch_snapshot()
        except FetchError as exc:
            print(f"fetch failed: {exc}", file=sys.stderr)
            return 2
        raw_bytes = _serialise_snapshot(snapshot)
        if (
            pin is not None
            and _sha256(raw_bytes) != pin
            and not args.accept_new_snapshot
        ):
            print(
                "new snapshot hash differs from pin; stopping without "
                "overwriting (pass --accept-new-snapshot to accept a "
                "deliberate re-snapshot)",
                file=sys.stderr,
            )
            return 2
        raw_path.parent.mkdir(parents=True, exist_ok=True)
        raw_path.write_bytes(raw_bytes)

    assert snapshot is not None and raw_bytes is not None
    tables, info = build_all_tables(_jobs_from_snapshot(snapshot), lexicon, profile)
    print(
        f"funnel S0={info['s0']} S1-dropped={info['s1_dropped']} "
        f"S2={info['s2']} S3={info['s3']}"
    )
    if info["s2"] < 30:
        print(
            f"stop: analysis universe n={info['s2']} < 30; not writing "
            "findings (plan section 9)",
            file=sys.stderr,
        )
        return 3
    write_tables(tables, root / "data" / "processed")
    if fetched:
        _write_data_source(root, snapshot, raw_bytes, info)
    print(f"wrote {len(TABLE_NAMES)} processed tables under {root / 'data'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
