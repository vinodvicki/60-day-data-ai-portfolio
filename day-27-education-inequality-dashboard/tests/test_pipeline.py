"""Day 27 pipeline: panel shape, sentinels, D2, offline rebuild, SQLite content."""

from __future__ import annotations

import json
import shutil
import sqlite3
import struct
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src import stats
from src.data_pipeline import (
    PROCESSED,
    ROOT,
    build_downstream,
    build_state_panel,
    load_panels,
    run_offline,
    synthetic_panel,
)

STATES = ["CA", "TX", "NY", "FL", "MA", "WY"]
PANEL_COLUMNS = stats.PANEL_COLUMNS


def _panel() -> pd.DataFrame:
    return pd.concat(load_panels(), ignore_index=True)


def _micro_units(value: float | np.integer | np.floating) -> int:
    """Integer micro-units for tolerance comparison (Day 26 rule)."""
    return round(float(value) * 1_000_000)


def _assert_csv_close(actual: pd.DataFrame, expected: pd.DataFrame, label: str) -> None:
    """Tolerance-based CSV comparison: same shape/columns, micro-unit diff <= 1."""
    assert list(actual.columns) == list(expected.columns), label
    assert len(actual) == len(expected), label
    for col in actual.columns:
        a_vals = actual[col].tolist()
        e_vals = expected[col].tolist()
        for a_val, e_val in zip(a_vals, e_vals, strict=True):
            if pd.isna(a_val) and pd.isna(e_val):
                continue
            if isinstance(a_val, (int, float, np.integer, np.floating)) and isinstance(
                e_val, (int, float, np.integer, np.floating)
            ):
                assert abs(_micro_units(a_val) - _micro_units(e_val)) <= 1, (
                    label,
                    col,
                    a_val,
                    e_val,
                )
            else:
                assert a_val == e_val, (label, col, a_val, e_val)


def _sqlite_content(db_path: Path) -> dict[str, object]:
    """Content fingerprint of a SQLite DB: schema + rows as multisets."""
    with sqlite3.connect(db_path) as conn:
        tables = [
            r[0]
            for r in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
            ).fetchall()
        ]
        info: dict[str, object] = {"tables": tables}
        for table in tables:
            schema = conn.execute(f"PRAGMA table_info({table})").fetchall()
            info[f"schema:{table}"] = [
                (row[1], row[2], row[3], row[5]) for row in schema
            ]
            columns = [row[1] for row in schema]
            count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            info[f"count:{table}"] = count
            for col in columns:
                values = sorted(
                    conn.execute(f"SELECT {col} FROM {table}").fetchall(),
                    key=lambda v: (v[0] is None, str(v[0])),
                )
                info[f"values:{table}:{col}"] = values
        return info


def _assert_sqlite_content_equal(a: Path, b: Path) -> None:
    assert _sqlite_content(a) == _sqlite_content(b)


# --- Panel shape and content -------------------------------------------


def test_panel_files_shape() -> None:
    """6 per-state panel files, 20 frozen columns, years 2015-2019, 6 states."""
    for code in STATES:
        path = PROCESSED / f"panel_{code.lower()}.csv"
        assert path.exists()
        frame = pd.read_csv(path, dtype={"leaid": str})
        assert list(frame.columns) == PANEL_COLUMNS
        assert set(frame["state"]) == {code}
        # Two state-years are absent: the portal returns 0 EDFacts
        # grad-rate rows for WY 2016 and TX 2019, so no complete
        # district-years exist for them.
        expected_years = {2015, 2016, 2017, 2018, 2019}
        if code == "WY":
            expected_years = {2015, 2017, 2018, 2019}
        if code == "TX":
            expected_years = {2015, 2016, 2017, 2018}
        assert set(frame["year"]) == expected_years
        assert path.stat().st_size <= 1_000_000
    panel = _panel()
    assert set(panel["state"]) == set(STATES)
    assert len(panel) > 0


def test_no_negative_dollars_or_enrolment() -> None:
    """Sentinel handling: no negative dollar/enrolment value survives."""
    panel = _panel()
    for col in [
        "enrollment",
        "funding_per_pupil",
        "revenue_per_pupil",
        "cohort_num",
    ]:
        assert (panel[col] >= 0).all(), col
    assert (panel["grad_rate_pct"] >= 0).all()
    assert (panel["grad_rate_pct"] <= 100).all()


def test_enrolment_at_least_100() -> None:
    """Rule D1: every panel row has enrolment >= 100."""
    panel = _panel()
    assert (panel["enrollment"] >= 100).all()


def test_quintile_labels_recomputed_within_state_year() -> None:
    """Quintile labels recompute per state-year: Q1 lowest funding, Q5 highest."""
    panel = _panel()
    assert set(panel["funding_quintile"]) == {"Q1", "Q2", "Q3", "Q4", "Q5"}
    for (_state, _year), group in panel.groupby(["state", "year"]):
        q1_max = group.loc[group["funding_quintile"] == "Q1", "funding_per_pupil"].max()
        q5_min = group.loc[group["funding_quintile"] == "Q5", "funding_per_pupil"].min()
        assert q1_max <= q5_min


def test_poverty_bands_from_saipe_rate() -> None:
    """Poverty band follows the SAIPE rate thresholds."""
    panel = _panel()
    assert set(panel["poverty_band"]) <= {"Low", "Medium", "High"}
    assert ((panel["poverty_rate_pct"] < 10) == (panel["poverty_band"] == "Low")).all()
    assert ((panel["poverty_rate_pct"] > 20) == (panel["poverty_band"] == "High")).all()


def test_rule_d2_state_year_counts() -> None:
    """Rule D2: every state-year in the panel has n >= 30.

    28 state-years, not 30: WY 2016 and TX 2019 are absent (the portal
    returns 0 EDFacts grad-rate rows for both), so they are not
    state-years in the panel at all.
    """
    panel = _panel()
    counts = panel.groupby(["state", "year"]).size()
    assert len(counts) == 28
    assert ("WY", 2016) not in set(counts.index)
    assert ("TX", 2019) not in set(counts.index)
    assert (counts >= 30).all(), counts[counts < 30].to_dict()


def test_per_state_year_counts_match_data_source() -> None:
    """Per-state-year kept counts in data_source.json match the panel CSVs."""
    record = json.loads((ROOT / "data" / "data_source.json").read_text())
    panel = _panel()
    assert record["total_district_years"] == len(panel)
    assert record["synthetic"] is False
    for code in STATES:
        state_counts = record["per_state_year"][code]
        frame = panel[panel["state"] == code]
        assert state_counts["kept_total"] == len(frame)
        for year in [2015, 2016, 2017, 2018, 2019]:
            kept = state_counts["per_year"][str(year)]["kept"]
            assert kept == int((frame["year"] == year).sum())


def test_summaries_scopes() -> None:
    """summaries.csv has the 5 scopes with the frozen row counts."""
    summaries = pd.read_csv(PROCESSED / "summaries.csv")
    expected = {
        "state": 6,
        "state_year": 28,  # WY 2016 + TX 2019 absent (0 grad-rate rows)
        "year": 5,
        "poverty_band": 3,
        "funding_quintile": 5,
    }
    for scope, count in expected.items():
        assert int((summaries["scope"] == scope).sum()) == count, scope


def test_inference_and_ols_shapes() -> None:
    """inference.csv has 7 rows; ols_results.csv has the fitted terms."""
    inference = pd.read_csv(PROCESSED / "inference.csv")
    assert len(inference) == 7
    assert list(inference["test"]) == [
        "pearson_r_pooled",
        "pearson_r_demeaned",
        "ols_funding_per_1000",
        "ttest_q5_minus_q1",
        "ttest_high_minus_low_poverty",
        "ttest_econ_gap_vs_0",
        "ttest_race_gap_vs_0",
    ]
    ols = pd.read_csv(PROCESSED / "ols_results.csv")
    assert "funding_per_pupil_1000" in set(ols["term"])
    assert "const" in set(ols["term"])
    assert len(ols) == 13  # const + 3 slopes + 5 state + 4 year dummies


def test_high_low_gap_n_matches_band_counts() -> None:
    """High-Low poverty-band gap n in inference.csv equals Low + High
    panel rows (regression: the brief once carried the stale n = 6,411
    from before the SAIPE band patch; the correct n is 6,408)."""
    panel = _panel()
    band_counts = panel["poverty_band"].value_counts()
    low_n = int(band_counts["Low"])
    high_n = int(band_counts["High"])
    assert (low_n, high_n) == (2812, 3596)
    inference = pd.read_csv(PROCESSED / "inference.csv")
    row = inference[inference["test"] == "ttest_high_minus_low_poverty"].iloc[0]
    assert int(row["n"]) == low_n + high_n == 6408


# --- Synthetic fallback -------------------------------------------------


def test_synthetic_panel_shape() -> None:
    """Synthetic fallback: 1,200 district-years, frozen 20 columns."""
    frame = synthetic_panel()
    assert len(frame) == 1200
    assert list(frame.columns) == PANEL_COLUMNS
    assert set(frame["state"]) == set(STATES)
    assert (frame["enrollment"] >= 100).all()


# --- build_state_panel on fake fetched data -----------------------------


def _fake_fetched(
    n_districts: int = 35,
) -> dict[int, dict[str, list[dict[str, object]]]]:
    rng = np.random.default_rng(7)
    fetched: dict[int, dict[str, list[dict[str, object]]]] = {}
    for year in [2015, 2016, 2017, 2018, 2019]:
        finance: list[dict[str, object]] = []
        enrol: list[dict[str, object]] = []
        saipe: list[dict[str, object]] = []
        grad: list[dict[str, object]] = []
        for i in range(n_districts):
            leaid = 5600001 + i
            enrol_n = int(rng.integers(2000, 5000))
            exp = enrol_n * int(rng.integers(9000, 20000))
            rev = int(exp * 1.05)
            finance.append(
                {
                    "leaid": leaid,
                    "fips": 56,
                    "year": year,
                    "rev_total": rev,
                    "rev_fed_total": int(rev * 0.1),
                    "rev_state_total": int(rev * 0.45),
                    "rev_local_total": int(rev * 0.45),
                    "exp_current_elsec_total": exp,
                    "exp_current_instruction_total": int(exp * 0.6),
                    "enrollment_fall_school": enrol_n,
                    "enrollment_fall_responsible": enrol_n,
                }
            )
            enrol.append(
                {
                    "leaid": leaid,
                    "year": year,
                    "race": 99,
                    "sex": 99,
                    "enrollment": enrol_n,
                }
            )
            saipe.append(
                {
                    "leaid": leaid,
                    "district_name": f"District {i}",
                    "year": year,
                    "est_population_5_17_poverty_pct": float(rng.uniform(5, 25)),
                }
            )
            cohort = max(30, int(enrol_n * 0.07))
            grad.append(
                {
                    "leaid": leaid,
                    "lea_name": f"District {i}",
                    "year": year,
                    "cohort_num": cohort,
                    "grad_rate_midpt": round(float(rng.uniform(75, 97)), 2),
                    "race": 99,
                    "econ_disadvantaged": 99,
                    "disability": 99,
                    "lep": 99,
                    "homeless": 99,
                    "foster_care": 99,
                }
            )
            grad.append(
                {
                    "leaid": leaid,
                    "lea_name": f"District {i}",
                    "year": year,
                    "cohort_num": cohort // 2,
                    "grad_rate_midpt": round(float(rng.uniform(70, 92)), 2),
                    "race": 99,
                    "econ_disadvantaged": 1,
                    "disability": 99,
                    "lep": 99,
                    "homeless": 99,
                    "foster_care": 99,
                }
            )
            for race in [1, 2, 5]:
                grad.append(
                    {
                        "leaid": leaid,
                        "lea_name": f"District {i}",
                        "year": year,
                        "cohort_num": cohort // 3,
                        "grad_rate_midpt": round(float(rng.uniform(70, 97)), 2),
                        "race": race,
                        "econ_disadvantaged": 99,
                        "disability": 99,
                        "lep": 99,
                        "homeless": 99,
                        "foster_care": 99,
                    }
                )
        # One sentinel finance row and one suppressed grad row per year.
        finance.append(
            {
                "leaid": 5699999,
                "fips": 56,
                "year": year,
                "rev_total": 1000,
                "rev_fed_total": 100,
                "rev_state_total": 450,
                "rev_local_total": 450,
                "exp_current_elsec_total": -1,
                "exp_current_instruction_total": 600,
                "enrollment_fall_school": 500,
                "enrollment_fall_responsible": 500,
            }
        )
        grad.append(
            {
                "leaid": 5699998,
                "lea_name": "Suppressed District",
                "year": year,
                "cohort_num": 40,
                "grad_rate_midpt": None,
                "race": 99,
                "econ_disadvantaged": 99,
                "disability": 99,
                "lep": 99,
                "homeless": 99,
                "foster_care": 99,
            }
        )
        fetched[year] = {
            "finance": finance,
            "enrollment": enrol,
            "saipe": saipe,
            "grad_rates": grad,
        }
    return fetched


def test_build_state_panel_fake_fetch() -> None:
    """Panel build on fake fetched data: sentinel + suppressed rows dropped."""
    frame, counts = build_state_panel("WY", _fake_fetched())
    assert len(frame) == 35 * 5
    assert list(frame.columns) == PANEL_COLUMNS
    assert counts["kept_total"] == 175
    assert "5699999" not in set(frame["leaid"])
    assert frame["econ_gap_pct"].notna().all()
    assert frame["race_gap_pct"].notna().all()
    assert (frame["funding_per_pupil"] > 0).all()


# --- Offline rebuild -----------------------------------------------------


def test_offline_rebuild_reproduces_files(tmp_path: Path) -> None:
    """--offline rebuild: deterministic CSVs byte-identical, model CSVs
    tolerance-based (micro-unit rule), SQLite content-based. Also proves
    data_source.json is not clobbered by an offline run."""
    deterministic = [
        "panel_ca.csv",
        "panel_tx.csv",
        "panel_ny.csv",
        "panel_fl.csv",
        "panel_ma.csv",
        "panel_wy.csv",
        "equity_gaps.csv",
        "summaries.csv",
        "inference.csv",
        "ols_results.csv",
    ]
    model_files = ["classifier_metrics.csv", "fairness.csv"]
    before_bytes = {name: (PROCESSED / name).read_bytes() for name in deterministic}
    before_model = {name: pd.read_csv(PROCESSED / name) for name in model_files}
    db_before = tmp_path / "before.sqlite"
    shutil.copy(PROCESSED / "district_panel.sqlite", db_before)
    source_before = (ROOT / "data" / "data_source.json").read_bytes()

    run_offline()

    for name in deterministic:
        assert (PROCESSED / name).read_bytes() == before_bytes[name], name
    for name in model_files:
        _assert_csv_close(pd.read_csv(PROCESSED / name), before_model[name], name)
    _assert_sqlite_content_equal(PROCESSED / "district_panel.sqlite", db_before)
    assert (ROOT / "data" / "data_source.json").read_bytes() == source_before


def test_sqlite_content_compare_rejects_genuine_change(tmp_path: Path) -> None:
    """Version-stamp regression test (Day 26 lesson): stamping a SQLite
    version DIFFERENT from the committed file's own must still pass the
    content comparison, and a genuine value change must fail it."""
    committed = PROCESSED / "district_panel.sqlite"
    committed_version = struct.unpack(">I", committed.read_bytes()[96:100])[0]
    other_version = 3046001 if committed_version != 3046001 else 3045001

    stamped = tmp_path / "stamped.sqlite"
    shutil.copy(committed, stamped)
    raw = bytearray(stamped.read_bytes())
    raw[96:100] = struct.pack(">I", other_version)
    stamped.write_bytes(bytes(raw))
    assert struct.unpack(">I", stamped.read_bytes()[96:100])[0] == other_version
    _assert_sqlite_content_equal(committed, stamped)

    changed = tmp_path / "changed.sqlite"
    shutil.copy(committed, changed)
    with sqlite3.connect(changed) as conn:
        conn.execute(
            "UPDATE district_panel SET funding_per_pupil = funding_per_pupil + 1 "
            "WHERE rowid = 1"
        )
        conn.commit()
    with pytest.raises(AssertionError):
        _assert_sqlite_content_equal(committed, changed)

    dropped = tmp_path / "dropped.sqlite"
    shutil.copy(committed, dropped)
    with sqlite3.connect(dropped) as conn:
        conn.execute("DELETE FROM district_panel WHERE rowid = 1")
        conn.commit()
    with pytest.raises(AssertionError):
        _assert_sqlite_content_equal(committed, dropped)


def test_sqlite_under_1mb() -> None:
    """Committed SQLite DB stays under 1 MB."""
    assert (PROCESSED / "district_panel.sqlite").stat().st_size <= 1_000_000


def test_build_downstream_scopes(tiny_panel: pd.DataFrame) -> None:
    """Downstream builder returns all 6 derived tables for a fixture panel."""
    derived = build_downstream(tiny_panel)
    assert set(derived["summaries"]["scope"]) == {
        "state",
        "state_year",
        "year",
        "poverty_band",
        "funding_quintile",
    }
    assert len(derived["inference"]) == 7
    assert len(derived["classifier_metrics"]) == 4
    # 2 models x 2 variants x the bands reaching n >= 30 in test 2019.
    assert len(derived["fairness"]) >= 4
    assert len(derived["fairness"]) % 4 == 0
    assert (derived["fairness"]["n"] >= 30).all()
