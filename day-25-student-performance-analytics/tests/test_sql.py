"""Day 25 SQL tests: the committed SQLite DB and the four canonical queries."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

from src import sql_queries

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
DB = PROCESSED / "students.sqlite"


def test_db_shape() -> None:
    """Table students: 1,044 rows, 34 columns (33 source + subject)."""
    with sqlite3.connect(DB) as conn:
        assert conn.execute("SELECT COUNT(*) FROM students").fetchone()[0] == 1044
        cols = [r[1] for r in conn.execute("PRAGMA table_info(students)")]
        assert len(cols) == 34
        assert cols[-1] == "subject"
        assert "G3" in cols and "absences" in cols and "studytime" in cols


def test_four_canonical_queries_exist() -> None:
    """Exactly the four plan queries — no other SQL is written anywhere."""
    assert set(sql_queries.QUERIES) == {
        "pass_by_subject",
        "mean_by_studytime",
        "mean_by_failures",
        "at_risk_by_subject",
    }


def test_sql_pass_by_subject_matches_csv() -> None:
    """SQL pass rates match students.csv exactly (67.09% / 84.59%)."""
    results = sql_queries.run_queries(DB)
    frame = results["pass_by_subject"]
    assert len(frame) == 2
    students = pd.read_csv(PROCESSED / "students.csv")
    for _, row in frame.iterrows():
        subset = students[students["subject"] == str(row["subject"])]
        assert int(row["n"]) == len(subset)
        assert abs(float(row["mean_g3"]) - float(subset["G3"].mean())) < 1e-9
        assert abs(float(row["pass_rate"]) - float((subset["G3"] >= 10).mean())) < 1e-9
    mat = frame[frame["subject"] == "Mathematics"].iloc[0]
    por = frame[frame["subject"] == "Portuguese"].iloc[0]
    assert abs(float(mat["pass_rate"]) - 0.6709) < 0.001
    assert abs(float(por["pass_rate"]) - 0.8459) < 0.001


def test_sql_group_means_match_summaries() -> None:
    """SQL studytime/failures means match summaries.csv (Combined scope)."""
    results = sql_queries.run_queries(DB)
    summaries = pd.read_csv(PROCESSED / "summaries.csv")
    for key, grouping in [
        ("mean_by_studytime", "studytime"),
        ("mean_by_failures", "failures"),
    ]:
        combined = summaries[
            (summaries["grouping"] == grouping) & (summaries["subject"] == "Combined")
        ]
        assert len(results[key]) == len(combined)
        for _, row in results[key].iterrows():
            level = str(int(row[grouping]))  # SQL returns ints; CSV levels are str
            match = combined[combined["level"].astype(str) == level]
            assert len(match) == 1
            assert abs(float(row["mean_g3"]) - float(match.iloc[0]["mean_g3"])) < 1e-6
            assert int(row["n"]) == int(match.iloc[0]["n"])


def test_sql_at_risk_matches_csv() -> None:
    """SQL at-risk counts match at_risk.csv: 140 Mathematics, 118 Portuguese."""
    results = sql_queries.run_queries(DB)
    frame = results["at_risk_by_subject"]
    assert len(frame) == 2
    at_risk = pd.read_csv(PROCESSED / "at_risk.csv")
    for _, row in frame.iterrows():
        assert int(row["n_at_risk"]) == int(
            (at_risk["subject"] == str(row["subject"])).sum()
        )
    mat = frame[frame["subject"] == "Mathematics"].iloc[0]
    por = frame[frame["subject"] == "Portuguese"].iloc[0]
    assert int(mat["n_at_risk"]) == 140
    assert int(por["n_at_risk"]) == 118
    assert int(frame["n_at_risk"].sum()) == 258
