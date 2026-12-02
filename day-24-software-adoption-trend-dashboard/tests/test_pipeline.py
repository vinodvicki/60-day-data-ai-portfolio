"""Day 24 — pipeline tests (raw-file shape, processed files, offline
reproducibility, the §0 no-threshold rule, the flagship skip rule)."""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path
from typing import ClassVar

import pandas as pd
import pytest

from src.data_pipeline import (
    ITEMS,
    build_processed,
    days_since_push,
    fetch_search_count,
    releases_in_window,
    trim_flagship,
    trim_release,
)

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"

EXPECTED_META_FIELDS = {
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
}


def _hash_file(path: Path) -> str:
    """SHA-256 of a file's bytes."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_raw_meta_files_exist_for_all_items() -> None:
    """One trimmed raw JSON per item (17), plus search_counts.json."""
    for entry in ITEMS:
        real = RAW_DIR / f"{entry['slug']}_meta.json"
        synth = RAW_DIR / f"{entry['slug']}_synthetic.json"
        assert real.exists() or synth.exists(), f"no raw file for {entry['item']}"
    assert (RAW_DIR / "search_counts.json").exists()


def test_trim_flagship_keeps_only_kept_fields() -> None:
    """Trimming keeps exactly the 10 §3 fields (+ owner_login) and drops
    the full owner object, assets, and reactions."""
    raw = {
        "full_name": "python/cpython",
        "description": "The Python programming language",
        "topics": ["python"],
        "stargazers_count": 78505,
        "forks_count": 36491,
        "open_issues_count": 9380,
        "pushed_at": "2026-12-01T13:50:54Z",
        "language": "Python",
        "archived": False,
        "html_url": "https://github.com/python/cpython",
        "owner": {"login": "python", "id": 1525981, "avatar_url": "x"},
        "assets": [{"id": 1}],
        "reactions": {"total_count": 5},
        "license": {"key": "psf"},
    }
    trimmed = trim_flagship(raw)
    assert set(trimmed.keys()) == EXPECTED_META_FIELDS
    assert trimmed["owner_login"] == "python"
    assert trimmed["stargazers_count"] == 78505


def test_trim_release_body_truncated_to_2000_chars() -> None:
    """Release bodies are truncated to 2,000 chars at fetch time."""
    raw = {
        "tag_name": "v1.0",
        "name": "Release 1.0",
        "published_at": "2026-06-01T00:00:00Z",
        "body": "x" * 5000,
        "draft": False,
        "prerelease": False,
    }
    trimmed = trim_release(raw)
    assert len(trimmed["body"]) == 2000
    assert trimmed["tag_name"] == "v1.0"


def test_releases_in_window_counts_and_lower_bound() -> None:
    """Cadence counts non-draft releases in [2025-12-01, 2026-12-01];
    exactly 100 returned with the oldest inside the window is a lower
    bound; drafts/prereleases are excluded."""
    releases = [
        {
            "tag_name": f"v{i}",
            "name": "",
            "published_at": "2026-06-01T00:00:00Z",
            "body": "",
            "draft": False,
            "prerelease": False,
        }
        for i in range(5)
    ]
    releases.append(
        {
            "tag_name": "draft",
            "name": "",
            "published_at": "2026-06-01T00:00:00Z",
            "body": "",
            "draft": True,
            "prerelease": False,
        }
    )
    releases.append(
        {
            "tag_name": "old",
            "name": "",
            "published_at": "2024-06-01T00:00:00Z",
            "body": "",
            "draft": False,
            "prerelease": False,
        }
    )
    count, lower_bound = releases_in_window(releases)
    assert count == 5
    assert lower_bound is False

    hundred = [
        {
            "tag_name": f"v{i}",
            "name": "",
            "published_at": "2026-06-01T00:00:00Z",
            "body": "",
            "draft": False,
            "prerelease": False,
        }
        for i in range(100)
    ]
    count, lower_bound = releases_in_window(hundred)
    assert count == 100
    assert lower_bound is True


def test_days_since_push_reference_date() -> None:
    """Days since push is counted against the 2026-12-01 reference date;
    a push on the reference date itself is 0 days."""
    assert days_since_push("2026-12-01T13:50:54Z") == 0
    assert days_since_push("2026-11-01T00:00:00Z") == 30
    assert days_since_push(None) is None


def test_new_repo_counts_shape() -> None:
    """new_repo_counts.csv has 51 rows (17 items × 3 years)."""
    frame = pd.read_csv(PROCESSED_DIR / "new_repo_counts.csv")
    assert len(frame) == 51
    assert list(frame.columns) == [
        "item",
        "group",
        "year",
        "new_repos",
        "query",
        "fetched_at",
    ]
    assert set(frame["item"].unique()) == {e["item"] for e in ITEMS}
    assert set(frame["year"].unique()) == {2023, 2024, 2025}
    assert (frame["new_repos"] > 0).all()


def test_indicators_shape_and_all_items_present() -> None:
    """indicators.csv has 17 rows — the §0 rule: no item is dropped by
    any minimum-support rule, and all 17 items are retained."""
    frame = pd.read_csv(PROCESSED_DIR / "indicators.csv")
    assert len(frame) == 17
    assert set(frame["item"].tolist()) == {e["item"] for e in ITEMS}
    assert frame["n_2025"].notna().all()


def test_flagship_health_shape() -> None:
    """flagship_health.csv has 17 rows, one per flagship."""
    frame = pd.read_csv(PROCESSED_DIR / "flagship_health.csv")
    assert len(frame) == 17
    assert set(frame["item"].tolist()) == {e["item"] for e in ITEMS}
    assert set(frame["flagship_status"].unique()) <= {
        "verified",
        "redirected",
        "unresolved — health indicators dropped",
    }


def test_clusters_shape() -> None:
    """clusters.csv has 17 rows with the 7 standardised features."""
    frame = pd.read_csv(PROCESSED_DIR / "clusters.csv")
    assert len(frame) == 17
    expected_z = {
        "z_log_new_repos",
        "z_growth_clipped",
        "z_share",
        "z_log_stars",
        "z_log_forks",
        "z_releases_365",
        "z_days_since_push",
    }
    assert expected_z <= set(frame.columns)
    assert frame["silhouette_score"].nunique() == 1


def test_nlp_terms_shape() -> None:
    """nlp_terms.csv has ≤170 per-item rows + 15 overall rows."""
    frame = pd.read_csv(PROCESSED_DIR / "nlp_terms.csv")
    per_item = frame[frame["item"] != "ALL"]
    overall = frame[frame["item"] == "ALL"]
    assert len(per_item) <= 170
    assert len(overall) == 15
    assert (per_item.groupby("item").size() <= 10).all()
    assert (frame["corpus_documents"] >= 0).all()
    assert (frame["corpus_tokens"] >= 0).all()


def test_cohort_shares_sum_to_100_percent() -> None:
    """Cohort shares sum to 100% (±0.1 pp) within each group and year."""
    frame = pd.read_csv(PROCESSED_DIR / "indicators.csv")
    for group in ("language", "framework"):
        group_frame = frame[frame["group"] == group]
        for year in ("2023", "2024", "2025"):
            total = group_frame[f"share_{year}"].sum()
            assert total == pytest.approx(1.0, abs=0.001), (group, year, total)


def test_momentum_in_range_or_blank() -> None:
    """Momentum scores lie in [0, 100]; a blank momentum means the
    flagship was unresolved (skip rule), never an imputation."""
    indicators = pd.read_csv(PROCESSED_DIR / "indicators.csv")
    health = pd.read_csv(PROCESSED_DIR / "flagship_health.csv")
    health_by_item = health.set_index("item")
    for _, row in indicators.iterrows():
        momentum = row["momentum"]
        if pd.isna(momentum):
            status = health_by_item.loc[row["item"], "flagship_status"]
            assert status == "unresolved — health indicators dropped"
        else:
            assert 0.0 <= float(momentum) <= 100.0


def test_offline_rebuild_is_byte_identical(tmp_path: Path) -> None:
    """Rebuilding the processed files from the committed raws (offline)
    reproduces them byte-identically."""
    raw_copy = tmp_path / "raw"
    shutil.copytree(RAW_DIR, raw_copy)
    processed_copy = tmp_path / "processed"
    build_processed(raw_copy, processed_copy)
    for name in (
        "new_repo_counts.csv",
        "indicators.csv",
        "flagship_health.csv",
        "clusters.csv",
        "nlp_terms.csv",
    ):
        assert _hash_file(processed_copy / name) == _hash_file(
            PROCESSED_DIR / name
        ), name


def test_fetch_search_count_uses_per_page_one() -> None:
    """The search fetch sends per_page=1 (counts only) — verified by
    inspecting the request through a stubbed session."""
    captured: dict[str, object] = {}

    class _Response:
        status_code = 200
        headers: ClassVar[dict[str, str]] = {}

        def json(self) -> dict[str, object]:
            return {"total_count": 123, "incomplete_results": False}

        def raise_for_status(self) -> None:
            return None

    class _Session:
        def get(
            self, url: str, params: dict[str, object] | None = None, timeout: int = 30
        ) -> _Response:
            captured["url"] = url
            captured["params"] = params or {}
            return _Response()

    record = fetch_search_count("language:python", 2025, _Session())  # type: ignore[arg-type]
    assert record["total_count"] == 123
    assert record["query"] == "language:python created:2025-01-01..2025-12-31"
    assert captured["params"] == {
        "q": "language:python created:2025-01-01..2025-12-31",
        "per_page": 1,
    }


def test_data_source_json_records_live_fetch() -> None:
    """data/data_source.json records the fetch date, items, and quota."""
    source = json.loads((ROOT / "data" / "data_source.json").read_text())
    assert source["fetch_date"] == "2026-12-01"
    assert source["synthetic"] is False
    assert len(source["items"]) == 17
    assert "quota_before" in source and "quota_after" in source
