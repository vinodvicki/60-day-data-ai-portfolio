import json
from pathlib import Path
from typing import Any

from conftest import ROOT, make_job

from src.data_pipeline import build_all_tables, write_tables
from src.lexicon import LexiconEntry, ProfileEntry
from src.make_charts import make_all_charts


def _root_with_tables(
    tmp_path: Path,
    jobs: list[dict[str, Any]],
    lexicon: list[LexiconEntry],
    profile: list[ProfileEntry],
) -> Path:
    tables, _info = build_all_tables(jobs, lexicon, profile)
    write_tables(tables, tmp_path / "data" / "processed")
    (tmp_path / "data" / "data_source.json").write_text(
        json.dumps(
            {
                "pub_date_min_utc": "2026-12-25T00:00:00Z",
                "pub_date_max_utc": "2027-01-01T00:00:00Z",
                "snapshot_date_utc": "2027-01-01",
            }
        ),
        encoding="utf-8",
    )
    return tmp_path


def test_five_charts_from_fixtures(
    tmp_path: Path,
    fixture_jobs: list[dict[str, Any]],
    lexicon: list[LexiconEntry],
    profile: list[ProfileEntry],
) -> None:
    root = _root_with_tables(tmp_path, fixture_jobs, lexicon, profile)
    paths = make_all_charts(root)
    assert len(paths) == 5
    for path in paths:
        assert path.exists() and path.stat().st_size > 1000


def test_fallback_branches(
    tmp_path: Path,
    lexicon: list[LexiconEntry],
    profile: list[ProfileEntry],
) -> None:
    # Thin scopes (<2 qualifying) and USD-yearly n<8 trigger fallbacks.
    jobs = [
        make_job(index, "Data Analyst", salaryCurrency="EUR") for index in range(1, 6)
    ]
    root = _root_with_tables(tmp_path, jobs, lexicon, profile)
    paths = make_all_charts(root)
    assert all(path.stat().st_size > 1000 for path in paths)
    assert (ROOT / "data" / "lexicon.csv").exists()
