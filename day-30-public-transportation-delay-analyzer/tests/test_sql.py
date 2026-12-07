"""Tests for the Day 30 SQL scorecard (SQLite, plan §5.2)."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd
import pytest

from src.data_pipeline import build_route_scorecard
from src.sql_queries import build_database, route_scorecard, stop_summary

ROOT = Path(__file__).resolve().parents[1]
TOLERANCE = 0.05


def test_sql_scorecard_agrees_with_pandas(predictions_frame: pd.DataFrame) -> None:
    """SQL scorecard equals the pandas scorecard within tolerance."""
    frame = predictions_frame.dropna(subset=["delay_minutes"])
    pandas_card = (
        build_route_scorecard(frame).sort_values("route").reset_index(drop=True)
    )
    # In-memory connection (build_database is covered separately below).
    mem = sqlite3.connect(":memory:")
    csv_frame = frame.copy()
    csv_frame["scheduled_time"] = csv_frame["scheduled_time"].astype(str)
    csv_frame["predicted_time"] = csv_frame["predicted_time"].astype(str)
    csv_frame.to_sql("predictions", mem, index=False, if_exists="replace")
    sql_card = route_scorecard(mem).sort_values("route").reset_index(drop=True)
    mem.close()
    assert list(sql_card["route"]) == list(pandas_card["route"])
    for col in (
        "on_time_pct",
        "mean_delay_min",
        "p90_delay_min",
        "pct_late",
        "reliability_score",
        "median_delay_min",
    ):
        pd.testing.assert_series_equal(
            sql_card[col],
            pandas_card[col],
            check_exact=False,
            rtol=TOLERANCE,
            atol=TOLERANCE,
        )
    pd.testing.assert_series_equal(sql_card["n"], pandas_card["n"])


def test_build_database_writes_predictions_table(
    tmp_path: Path, predictions_frame: pd.DataFrame
) -> None:
    """build_database writes a readable SQLite file with the predictions table."""
    frame = predictions_frame.dropna(subset=["delay_minutes"])
    db_path = tmp_path / "test.db"
    conn = build_database(frame, db_path)
    assert db_path.exists()
    count = conn.execute("SELECT COUNT(*) FROM predictions").fetchone()[0]
    assert count == len(frame)
    conn.close()


def test_stop_summary_sql_returns_n_per_stop(predictions_frame: pd.DataFrame) -> None:
    """Stop-summary SQL returns one row per stop with its observation count."""
    frame = predictions_frame.dropna(subset=["delay_minutes"])
    mem = sqlite3.connect(":memory:")
    csv_frame = frame.copy()
    csv_frame["scheduled_time"] = csv_frame["scheduled_time"].astype(str)
    csv_frame["predicted_time"] = csv_frame["predicted_time"].astype(str)
    csv_frame.to_sql("predictions", mem, index=False, if_exists="replace")
    summary = stop_summary(mem)
    mem.close()
    assert "n" in summary.columns
    assert int(summary["n"].sum()) == len(frame)
    assert (summary["n"] >= 1).all()


def test_sql_runs_against_committed_sqlite() -> None:
    """SQL scorecard runs against the committed delays.sqlite schema."""
    db_path = ROOT / "data" / "processed" / "delays.sqlite"
    if not db_path.exists():
        pytest.skip("delays.sqlite not built yet (live fetch still running)")
    with sqlite3.connect(db_path) as conn:
        card = route_scorecard(conn)
        stops = stop_summary(conn)
    assert not card.empty
    assert set(card["route"]) <= {
        "Red",
        "Orange",
        "Blue",
        "Green-B",
        "Green-C",
        "Green-D",
        "Green-E",
        "Mattapan",
    }
    assert (card["n"] > 0).all()
    assert not stops.empty
