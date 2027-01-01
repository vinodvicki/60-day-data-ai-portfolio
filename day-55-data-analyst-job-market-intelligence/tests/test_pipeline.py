import json
from pathlib import Path
from typing import Any

import pytest
from conftest import ROOT, make_job

from src.data_pipeline import (
    FetchError,
    build_all_tables,
    build_postings,
    fetch_snapshot,
    main,
    write_tables,
)
from src.lexicon import LexiconEntry, ProfileEntry


class FakeResponse:
    def __init__(
        self,
        status_code: int,
        payload: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        self.status_code = status_code
        self._payload = payload or {}
        self.headers = headers or {}

    def json(self) -> dict[str, Any]:
        return self._payload


class FakeSession:
    def __init__(self, responses: list[FakeResponse]) -> None:
        self.responses = responses
        self.calls: list[dict[str, Any]] = []

    def get(self, url: str, **kwargs: Any) -> FakeResponse:
        self.calls.append({"url": url, **kwargs})
        return self.responses.pop(0)


def _envelope(jobs: list[dict[str, Any]], **extra: Any) -> dict[str, Any]:
    return {
        "success": True,
        "jobs": jobs,
        "hasMore": False,
        "nextCursor": None,
        **extra,
    }


def test_funnel_and_duplicates(
    fixture_jobs: list[dict[str, Any]], lexicon: list[LexiconEntry]
) -> None:
    postings, posting_skills, info = build_postings(fixture_jobs, lexicon)
    assert info["s0"] == len(fixture_jobs)
    assert info["s1_dropped"] == 1
    assert info["excluded_missing_title"] == 1
    assert info["excluded_missing_description"] == 1
    assert info["excluded_short"] == 1
    assert info["s3"] == info["s2"] - 1
    assert info["duplicate_title_company_postings"] == 2
    assert info["multi_role_titles"] >= 1
    assert len(posting_skills) == info["s3"] * 30
    assert bool(postings["duplicate_title_company"].sum() == 2)


def test_fetch_pagination_and_retry() -> None:
    page1 = _envelope([make_job(1, "Data Analyst")], hasMore=True, nextCursor="abc")
    page2 = _envelope([make_job(2, "Data Scientist")])
    session = FakeSession(
        [
            FakeResponse(429, headers={"Retry-After": "1"}),
            FakeResponse(200, page1),
            FakeResponse(200, page2),
        ]
    )
    waits: list[float] = []
    snapshot = fetch_snapshot(session=session, sleep_fn=waits.append)
    assert snapshot["page_count"] == 2
    assert waits == [1.0]
    assert session.calls[-1]["params"]["cursor"] == "abc"
    assert "Day55" in session.calls[0]["headers"]["User-Agent"]


def test_fetch_malformed_and_second_failure() -> None:
    bad = FakeSession([FakeResponse(200, {"success": False, "jobs": []})])
    with pytest.raises(FetchError):
        fetch_snapshot(session=bad, sleep_fn=lambda _s: None)
    failing = FakeSession([FakeResponse(500), FakeResponse(503)])
    with pytest.raises(FetchError):
        fetch_snapshot(session=failing, sleep_fn=lambda _s: None)


def test_write_tables_deterministic(
    tmp_path: Path,
    fixture_jobs: list[dict[str, Any]],
    lexicon: list[LexiconEntry],
    profile: list[ProfileEntry],
) -> None:
    tables, _info = build_all_tables(fixture_jobs, lexicon, profile)
    write_tables(tables, tmp_path / "a")
    write_tables(tables, tmp_path / "b")
    for name in tables:
        assert (tmp_path / "a" / f"{name}.csv").read_bytes() == (
            tmp_path / "b" / f"{name}.csv"
        ).read_bytes()
    text = (tmp_path / "a" / "postings.csv").read_text(encoding="utf-8")
    assert "true" in text and "\r" not in text


def test_offline_writes_no_data_source(tmp_path: Path) -> None:
    # Copy committed inputs + a synthetic raw cache into a tmp root.
    (tmp_path / "data" / "raw").mkdir(parents=True)
    for name in ("lexicon.csv", "reference_profile.csv"):
        (tmp_path / "data" / name).write_bytes((ROOT / "data" / name).read_bytes())
    jobs = [make_job(index, "Data Analyst") for index in range(1, 35)]
    snapshot = {
        "retrieved_at_utc": "2027-01-01T00:00:00Z",
        "request_query": {"count": 100, "industry": "data-science"},
        "page_count": 1,
        "pages": [_envelope(jobs)],
    }
    (tmp_path / "data" / "raw" / "jobicy_snapshot.json").write_text(
        json.dumps(snapshot, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    assert main(["--offline", "--root", str(tmp_path)]) == 0
    assert not (tmp_path / "data" / "data_source.json").exists()
    assert (tmp_path / "data" / "processed" / "postings.csv").exists()
    # Hash-pin mismatch stops offline rebuild.
    (tmp_path / "data" / "data_source.json").write_text(
        json.dumps({"raw_sha256": "0" * 64}), encoding="utf-8"
    )
    assert main(["--offline", "--root", str(tmp_path)]) == 2
