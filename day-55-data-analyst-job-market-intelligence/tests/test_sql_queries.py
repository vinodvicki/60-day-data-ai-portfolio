from pathlib import Path
from typing import Any

import pytest
from conftest import ROOT

from src.data_pipeline import build_all_tables, write_tables
from src.lexicon import LexiconEntry, ProfileEntry
from src.sql_queries import load_tables_to_sqlite, run_named_query


def test_queries_reproduce_tables(
    tmp_path: Path,
    fixture_jobs: list[dict[str, Any]],
    lexicon: list[LexiconEntry],
    profile: list[ProfileEntry],
) -> None:
    processed = tmp_path / "data" / "processed"
    tables, _info = build_all_tables(fixture_jobs, lexicon, profile)
    write_tables(tables, processed)
    for name in ("lexicon.csv", "reference_profile.csv"):
        (tmp_path / "data" / name).write_bytes((ROOT / "data" / name).read_bytes())
    conn = load_tables_to_sqlite(processed)
    top = run_named_query(conn, "top_universe_skills")
    assert len(top) == 15
    assert top.iloc[0]["share"] >= top.iloc[-1]["share"]
    gap = run_named_query(conn, "analyst_family_gap_ranking")
    assert gap["gap_rank"].tolist() == sorted(gap["gap_rank"].tolist())
    assert len(gap) == 20
    geo = run_named_query(conn, "geo_eligibility_shares")
    assert geo.iloc[0]["geo_token"] == "USA"
    with pytest.raises(KeyError):
        run_named_query(conn, "nope")
