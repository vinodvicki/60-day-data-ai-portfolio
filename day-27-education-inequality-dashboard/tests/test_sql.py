"""Day 27 SQL: frozen 19-column table; canonical queries match the CSVs."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

from src import sql_queries
from src.data_pipeline import SQLITE_COLUMNS

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
DB = PROCESSED / "district_panel.sqlite"


def _panel() -> pd.DataFrame:
    frames = [
        pd.read_csv(PROCESSED / f"panel_{c.lower()}.csv", dtype={"leaid": str})
        for c in ["CA", "TX", "NY", "FL", "MA", "WY"]
    ]
    return pd.concat(frames, ignore_index=True)


def test_db_exists_with_frozen_columns() -> None:
    """One table, district_panel, with exactly the frozen 19 columns."""
    assert DB.exists()
    with sqlite3.connect(DB) as conn:
        rows = conn.execute("PRAGMA table_info(district_panel)").fetchall()
    columns = [row[1] for row in rows]
    assert columns == SQLITE_COLUMNS
    assert len(columns) == 19


def test_db_row_count_matches_panel() -> None:
    """SQLite row count equals the combined panel CSV row count."""
    panel = _panel()
    with sqlite3.connect(DB) as conn:
        count = conn.execute("SELECT COUNT(*) FROM district_panel").fetchone()[0]
    assert count == len(panel)


def test_canonical_queries_return_expected_shapes() -> None:
    """Each of the 5 canonical queries returns its expected shape."""
    results = sql_queries.run_queries(DB)
    assert set(results) == {
        "panel_by_state",
        "funding_by_state",
        "grad_by_poverty_band",
        "grad_by_quintile",
        "econ_gap_by_state",
    }
    assert len(results["panel_by_state"]) == 6
    assert len(results["funding_by_state"]) == 6
    assert len(results["grad_by_poverty_band"]) == 3
    assert len(results["grad_by_quintile"]) == 5
    assert len(results["econ_gap_by_state"]) == 6


def test_sql_panel_counts_match_csvs() -> None:
    """SQL panel counts by state match the panel CSVs exactly."""
    panel = _panel()
    results = sql_queries.run_queries(DB)
    counts = results["panel_by_state"].set_index("state")["n"]
    for state_code, frame in panel.groupby("state"):
        assert int(counts[state_code]) == len(frame)


def test_sql_rates_match_summaries() -> None:
    """SQL cohort-weighted rates match summaries.csv within 0.01 pp."""
    summaries = pd.read_csv(PROCESSED / "summaries.csv")
    results = sql_queries.run_queries(DB)
    band_rows = summaries[summaries["scope"] == "poverty_band"].set_index("level")
    sql_bands = results["grad_by_poverty_band"].set_index("poverty_band")[
        "grad_rate_w_pct"
    ]
    for band in sql_bands.index:
        assert (
            abs(float(sql_bands[band]) - float(band_rows.loc[band, "grad_rate_w_pct"]))
            <= 0.01
        )
    quint_rows = summaries[summaries["scope"] == "funding_quintile"].set_index("level")
    sql_q = results["grad_by_quintile"].set_index("funding_quintile")["grad_rate_w_pct"]
    for quintile in sql_q.index:
        assert (
            abs(
                float(sql_q[quintile])
                - float(quint_rows.loc[quintile, "grad_rate_w_pct"])
            )
            <= 0.01
        )


def test_sql_funding_matches_summaries() -> None:
    """SQL mean funding per pupil matches summaries.csv within $1."""
    summaries = pd.read_csv(PROCESSED / "summaries.csv")
    results = sql_queries.run_queries(DB)
    funding = results["funding_by_state"].set_index("state")["mean_funding_per_pupil"]
    state_rows = summaries[summaries["scope"] == "state"].set_index("level")
    for state_code in funding.index:
        assert (
            abs(
                float(funding[state_code])
                - float(state_rows.loc[state_code, "funding_per_pupil_mean"])
            )
            <= 1.0
        )
