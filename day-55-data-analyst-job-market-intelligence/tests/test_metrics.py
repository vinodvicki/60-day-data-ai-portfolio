import math
from typing import Any

import pandas as pd
import pytest

from src.data_pipeline import build_all_tables, build_postings
from src.lexicon import LexiconEntry, ProfileEntry
from src.metrics import (
    normalize_geo_tokens,
    salary_flags,
    thin_small_status,
    wilson_interval,
)


def test_wilson_known_values() -> None:
    share, low, high = wilson_interval(0, 10)
    assert share == 0.0 and low == 0.0 and high is not None and high > 0.2
    share, low, high = wilson_interval(10, 10)
    assert share == 1.0 and high == 1.0 and low is not None and low < 0.8
    share, low, high = wilson_interval(5, 10)
    assert share == 0.5
    assert low == pytest.approx(0.236593, abs=1e-6)
    assert high == pytest.approx(0.763407, abs=1e-6)
    assert wilson_interval(0, 0) == (None, None, None)


def test_thin_small_thresholds() -> None:
    assert thin_small_status(0) == (False, False, "no_postings")
    assert thin_small_status(9) == (True, False, "thin")
    assert thin_small_status(10) == (False, True, "small")
    assert thin_small_status(20) == (False, False, "ok")


def test_geo_tokens() -> None:
    assert normalize_geo_tokens("United States, USA, UK") == ["USA", "UK"]
    assert normalize_geo_tokens("") == ["Unknown"]
    assert normalize_geo_tokens(None) == ["Unknown"]
    assert normalize_geo_tokens("Europe, Spain") == ["Europe", "Spain"]
    assert normalize_geo_tokens("Global") == ["Worldwide"]


def test_salary_flags() -> None:
    assert salary_flags(100.0, 140.0) == (True, True)
    assert salary_flags(100.0, None) == (True, False)
    assert salary_flags(0.0, 0.0) == (False, False)
    assert salary_flags(140.0, 100.0) == (True, False)
    assert salary_flags(None, None) == (False, False)


def test_tables_on_fixtures(
    fixture_jobs: list[dict[str, Any]],
    lexicon: list[LexiconEntry],
    profile: list[ProfileEntry],
) -> None:
    tables, info = build_all_tables(fixture_jobs, lexicon, profile)
    assert len(tables["role_summary"]) == 10
    assert len(tables["skill_summary"]) == 300
    assert len(tables["skill_cooccurrence"]) == 435
    assert len(tables["gap_briefing"]) == 30
    assert info["s1_dropped"] == 1
    gap = tables["gap_briefing"]
    assert gap[gap["profile_level"] == "have"]["gap_rank"].isna().all()
    ranks = sorted(gap["gap_rank"].dropna().astype(int).tolist())
    assert ranks == list(range(1, 21))
    salary = tables["salary_summary"]
    universe = salary[
        (salary["row_type"] == "usd_yearly_stats") & (salary["scope"] == "universe")
    ].iloc[0]
    assert universe["status"] == "ok"
    assert float(universe["median_midpoint"]) == pytest.approx(120000.0)
    bi = salary[
        (salary["row_type"] == "usd_yearly_stats") & (salary["scope"] == "bi_analyst")
    ].iloc[0]
    assert bi["status"] == "suppressed_thin"
    assert math.isnan(float(bi["median_midpoint"]))


def test_cooccurrence_and_role_zero(
    lexicon: list[LexiconEntry],
) -> None:
    postings, posting_skills, _info = build_postings([], lexicon)
    assert len(postings) == 0
    assert isinstance(posting_skills, pd.DataFrame)
