from pathlib import Path

import pytest

from src.lexicon import (
    LexiconEntry,
    extract_mentions,
    load_lexicon,
    load_reference_profile,
    strip_html,
)


def _mentions(lexicon: list[LexiconEntry], text: str) -> dict[str, bool]:
    return extract_mentions(text, lexicon)


def test_strip_html_entities() -> None:
    assert strip_html("<p>SQL &amp; Python</p><p>dbt</p>") == "SQL & Python dbt"
    assert strip_html("") == ""


def test_traps(lexicon: list[LexiconEntry]) -> None:
    assert not _mentions(lexicon, "excellent communication")["Excel"]
    assert not _mentions(lexicon, "you excel at analysis")["Excel"]
    assert _mentions(lexicon, "proficiency in Excel")["Excel"]
    assert not _mentions(lexicon, "R&D budget")["R"]
    assert _mentions(lexicon, "R programming")["R"]
    assert _mentions(lexicon, "experience in R")["R"]
    assert not _mentions(lexicon, "sas lowercase")["SAS"]
    assert _mentions(lexicon, "SAS programming")["SAS"]
    assert not _mentions(lexicon, "spark innovation")["Spark"]
    assert _mentions(lexicon, "Apache Spark")["Spark"]
    assert _mentions(lexicon, "Spark, Airflow")["Spark"]
    assert _mentions(lexicon, "PowerBI")["Power BI"]
    assert _mentions(lexicon, "Power BI")["Power BI"]
    assert _mentions(lexicon, "MySQL")["SQL"]
    assert _mentions(lexicon, "ML models")["Machine learning"]
    assert not _mentions(lexicon, "ml models")["Machine learning"]
    assert not any(_mentions(lexicon, "Go services").values())
    assert not _mentions(lexicon, "reporting to the manager")["Dashboards & reporting"]


def test_loader_validation(tmp_path: Path, lexicon: list[LexiconEntry]) -> None:
    bad = tmp_path / "lexicon.csv"
    bad.write_text("skill_order,skill,category,pattern,flags,notes\n1,SQL,X,[,i,\n")
    with pytest.raises(ValueError):
        load_lexicon(bad)
    profile_path = tmp_path / "profile.csv"
    profile_path.write_text("skill,profile_level,profile_note\nSQL,wrong,\n")
    with pytest.raises(ValueError):
        load_reference_profile(profile_path, lexicon)
    mismatch = tmp_path / "profile2.csv"
    mismatch.write_text("skill,profile_level,profile_note\nSQL,have,\n")
    with pytest.raises(ValueError):
        load_reference_profile(mismatch, lexicon)
