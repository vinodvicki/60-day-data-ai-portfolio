"""Day 27 — Education Inequality Dashboard: data pipeline.

Live fetch from the Urban Institute Education Data Portal (no key),
column-filtered at parse time; merges CCD finance + enrolment +
SAIPE poverty + EDFacts grad-rates into a district-year panel for
6 states x 2015-2019; writes the frozen processed files (plan §4).

CLI: ``python -m src.data_pipeline --live | --offline | --use-cache``
(run from the day folder). ``--live`` fetches and rebuilds
everything; ``--use-cache`` resumes from committed panel CSVs
without re-fetching completed states; ``--offline`` rebuilds
everything downstream of the panel with no network and never
rewrites ``data_source.json`` when a live record exists.
"""

from __future__ import annotations

import argparse
import json
import math
import sqlite3
import sys
import time
from pathlib import Path
from typing import Any, cast

import numpy as np
import pandas as pd
import requests

# Running as a script (python src/data_pipeline.py) puts src/ on
# sys.path, not the day folder — add the day folder first so `src.*`
# imports resolve (same bootstrap as tests/conftest.py).
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src import classify, fairness, stats
from src.sql_queries import run_queries

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
PROCESSED = DATA / "processed"
RAW = DATA / "raw"

BASE_URL = "https://educationdata.urban.org/api/v1/school-districts"
ACCESS_DATE = "2026-12-04"
ATTRIBUTION = (
    "Source: National Center for Education Statistics (Common Core of "
    "Data; EDFacts) and U.S. Census Bureau (SAIPE), via the Urban "
    "Institute Education Data Portal (educationdata.urban.org). "
    "Accessed 2026-12-04."
)

STATES: dict[str, str] = {
    "CA": "06",
    "TX": "48",
    "NY": "36",
    "FL": "12",
    "MA": "25",
    "WY": "56",
}
YEARS: list[int] = [2015, 2016, 2017, 2018, 2019]

FINANCE_COLUMNS = [
    "leaid",
    "fips",
    "year",
    "rev_total",
    "rev_fed_total",
    "rev_state_total",
    "rev_local_total",
    "exp_current_elsec_total",
    "exp_current_instruction_total",
    "enrollment_fall_school",
    "enrollment_fall_responsible",
]
ENROLLMENT_COLUMNS = ["leaid", "year", "enrollment"]
SAIPE_COLUMNS = ["leaid", "district_name", "year", "est_population_5_17_poverty_pct"]
GRAD_COLUMNS = [
    "leaid",
    "lea_name",
    "year",
    "cohort_num",
    "grad_rate_midpt",
    "race",
    "econ_disadvantaged",
    "disability",
    "lep",
    "homeless",
    "foster_care",
]

POLITE_DELAY_S = 1.0
MAX_CONSECUTIVE_5XX = 3
REQUEST_TIMEOUT_S = 300
MAX_FILE_BYTES = 1_000_000

SQLITE_COLUMNS: list[str] = [
    "state",
    "leaid",
    "year",
    "enrollment",
    "funding_per_pupil",
    "revenue_per_pupil",
    "instruction_share_bp",
    "local_share_bp",
    "state_share_bp",
    "federal_share_bp",
    "grad_rate_bp",
    "cohort_num",
    "poverty_rate_bp",
    "econ_gap_bp",
    "econ_cohort_num",
    "race_gap_bp",
    "race_slices_n",
    "funding_quintile",
    "poverty_band",
]

ENDPOINTS = {
    "finance": "ccd/finance/{year}/?fips={fips}",
    "enrollment": "ccd/enrollment/{year}/grade-99/?fips={fips}",
    "saipe": "saipe/{year}/?fips={fips}",
    "grad_rates": "edfacts/grad-rates/{year}/?fips={fips}",
}


def _norm_leaid(value: object) -> str:
    """Normalise a leaid to a zero-padded 7-character string."""
    text = str(value).strip()
    text = text.removesuffix(".0")
    return text.zfill(7)


def _clean(value: object) -> float | None:
    """Numeric value with NCES sentinels (-1/-2/-9) treated as missing."""
    if value is None:
        return None
    try:
        number = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None
    if math.isnan(number) or number < 0:
        return None
    return number


def _get(session: requests.Session, url: str) -> dict[str, Any]:
    """One GET with polite-use retry handling (honours Retry-After).

    Timeouts / connection errors on the large (~10 MB) pulls are
    retried up to 5 times with a back-off; 5xx/429 follow the plan's
    stop-after-3 rule.
    """
    consecutive_5xx = 0
    timeout_tries = 0
    while True:
        try:
            response = session.get(
                url,
                timeout=REQUEST_TIMEOUT_S,
                headers={
                    "User-Agent": "day27-portfolio-coder",
                    "Connection": "close",
                },
            )
        except (requests.exceptions.Timeout, requests.exceptions.ConnectionError):
            timeout_tries += 1
            if timeout_tries > 5:
                raise
            print(f"timeout fetching {url} (try {timeout_tries}/3), retrying ...")
            time.sleep(5.0 * timeout_tries)
            continue
        if response.status_code == 429 or response.status_code >= 500:
            consecutive_5xx += 1
            if consecutive_5xx >= MAX_CONSECUTIVE_5XX:
                raise RuntimeError(
                    f"stopping after {MAX_CONSECUTIVE_5XX} consecutive "
                    f"5xx/429 responses at {url} (last status "
                    f"{response.status_code})"
                )
            wait = response.headers.get("Retry-After")
            time.sleep(float(wait) if wait else 5.0)
            continue
        response.raise_for_status()
        return response.json()  # type: ignore[no-any-return]


def fetch_endpoint(endpoint: str, year: int, fips: str) -> list[dict[str, object]]:
    """Fetch one endpoint/state-year, following `next`, column-filtered.

    A fresh session is opened per endpoint call: the egress path is
    variably very slow (1-60 s per request) and a shared keep-alive
    session stalls on its second request, while fresh sessions complete.
    """
    template = ENDPOINTS[endpoint]
    url = f"{BASE_URL}/{template.format(year=year, fips=fips)}"
    kept = {
        "finance": FINANCE_COLUMNS,
        "enrollment": ENROLLMENT_COLUMNS,
        "saipe": SAIPE_COLUMNS,
        "grad_rates": GRAD_COLUMNS,
    }[endpoint]
    rows: list[dict[str, object]] = []
    while url:
        # A fresh session per page: reusing a session for a second page
        # of a paginated pull stalls on this egress path (TX grad-rates
        # page 2 timed out 4x on a shared session, 2 s on a fresh one).
        with requests.Session() as session:
            print(f"  GET {url[:110]} ...", flush=True)
            started = time.time()
            payload = _get(session, url)
            print(
                f"  <- {len(payload.get('results', []))} rows in "
                f"{time.time() - started:.1f}s",
                flush=True,
            )
        for row in payload.get("results", []):
            rows.append({col: row.get(col) for col in kept})
        next_url = payload.get("next")
        url = str(next_url) if next_url else ""
        if url:
            time.sleep(POLITE_DELAY_S)
    time.sleep(POLITE_DELAY_S)
    return rows


def fetch_state_year(state_fips: str, year: int) -> dict[str, list[dict[str, object]]]:
    """Fetch the 4 endpoints for one state-year (sequential, polite)."""
    return {
        endpoint: fetch_endpoint(endpoint, year, state_fips) for endpoint in ENDPOINTS
    }


def _all_student(row: dict[str, object]) -> bool:
    return (
        row.get("race") == 99
        and row.get("econ_disadvantaged") == 99
        and row.get("disability") == 99
        and row.get("lep") == 99
        and row.get("homeless") == 99
        and row.get("foster_care") == 99
    )


def _econ_slice(row: dict[str, object]) -> bool:
    return (
        row.get("race") == 99
        and row.get("econ_disadvantaged") == 1
        and row.get("disability") == 99
        and row.get("lep") == 99
        and row.get("homeless") == 99
        and row.get("foster_care") == 99
    )


def _race_slice(row: dict[str, object]) -> bool:
    return (
        row.get("race") != 99
        and row.get("econ_disadvantaged") == 99
        and row.get("disability") == 99
        and row.get("lep") == 99
        and row.get("homeless") == 99
        and row.get("foster_care") == 99
    )


def build_state_panel(
    state: str, fetched: dict[int, dict[str, list[dict[str, object]]]]
) -> tuple[pd.DataFrame, dict[str, object]]:
    """Merge one state's 5 fetched years into its panel frame + counts."""
    per_year_counts: dict[str, dict[str, int]] = {}
    counts: dict[str, object] = {"state": state, "per_year": per_year_counts}
    rows: list[dict[str, object]] = []
    excluded_quintile_years: list[str] = []
    for year in YEARS:
        year_data = fetched[year]
        finance = year_data["finance"]
        enrol = {
            (_norm_leaid(r["leaid"]), int(str(r["year"]))): _clean(r.get("enrollment"))
            for r in year_data["enrollment"]
            if r.get("race") == 99 and r.get("sex") == 99
        }
        saipe = {
            (_norm_leaid(r["leaid"]), int(str(r["year"]))): r
            for r in year_data["saipe"]
        }
        grad_all: dict[tuple[str, int], dict[str, object]] = {}
        grad_econ: dict[tuple[str, int], dict[str, object]] = {}
        grad_race: dict[tuple[str, int], list[dict[str, object]]] = {}
        suppressed = 0
        for row in year_data["grad_rates"]:
            key = (_norm_leaid(row["leaid"]), int(str(row["year"])))
            if _all_student(row):
                if row.get("grad_rate_midpt") is None:
                    suppressed += 1
                else:
                    grad_all[key] = row
            elif _econ_slice(row):
                grad_econ[key] = row
            elif _race_slice(row):
                grad_race.setdefault(key, []).append(row)
        y_counts: dict[str, int] = {
            "finance_rows": len(finance),
            "enrollment_rows": len(year_data["enrollment"]),
            "saipe_rows": len(year_data["saipe"]),
            "grad_rows": len(year_data["grad_rates"]),
            "grad_suppressed_all_slice": suppressed,
            "sentinel_finance_rows": 0,
            "no_grad_match": 0,
            "no_saipe_match": 0,
            "enrollment_fallback_used": 0,
            "enrollment_below_100": 0,
            "kept": 0,
        }
        year_rows: list[dict[str, object]] = []
        for fin in finance:
            leaid = _norm_leaid(fin["leaid"])
            key = (leaid, year)
            exp_total = _clean(fin.get("exp_current_elsec_total"))
            rev_total = _clean(fin.get("rev_total"))
            # A $0 expenditure or revenue total is not a real funding
            # observation (it would divide by zero in the share metrics).
            if not exp_total or not rev_total:
                y_counts["sentinel_finance_rows"] += 1
                continue
            enrollment = _clean(fin.get("enrollment_fall_school"))
            if enrollment is None:
                enrollment = _clean(fin.get("enrollment_fall_responsible"))
                if enrollment is not None:
                    y_counts["enrollment_fallback_used"] += 1
            if enrollment is None:
                enrollment = enrol.get(key)
                if enrollment is not None:
                    y_counts["enrollment_fallback_used"] += 1
            if enrollment is None or enrollment <= 0:
                y_counts["sentinel_finance_rows"] += 1
                continue
            if enrollment < 100:
                y_counts["enrollment_below_100"] += 1
                continue
            grad = grad_all.get(key)
            if grad is None:
                y_counts["no_grad_match"] += 1
                continue
            cohort = _clean(grad.get("cohort_num"))
            grad_rate = _clean(grad.get("grad_rate_midpt"))
            if cohort is None or cohort <= 0 or grad_rate is None:
                y_counts["no_grad_match"] += 1
                continue
            saipe_row = saipe.get(key)
            if saipe_row is None:
                y_counts["no_saipe_match"] += 1
                continue
            poverty = _clean(saipe_row.get("est_population_5_17_poverty_pct"))
            if poverty is None:
                y_counts["no_saipe_match"] += 1
                continue
            # The API returns the SAIPE rate as a proportion (0-1)
            # despite the "_pct" field name (observed range 0.01-0.61,
            # e.g. WY 2016: 0.112583); convert to percent. A genuine
            # sub-1% district poverty rate does not occur in this data.
            if poverty <= 1:
                poverty = poverty * 100
            name = str(saipe_row.get("district_name") or "") or str(
                grad.get("lea_name") or ""
            )
            instr = _clean(fin.get("exp_current_instruction_total"))
            rev_fed = _clean(fin.get("rev_fed_total"))
            rev_state = _clean(fin.get("rev_state_total"))
            rev_local = _clean(fin.get("rev_local_total"))
            econ_gap: float | None = None
            econ_cohort: int | None = None
            econ_row = grad_econ.get(key)
            if econ_row is not None:
                econ_rate = _clean(econ_row.get("grad_rate_midpt"))
                econ_n = _clean(econ_row.get("cohort_num"))
                if (
                    econ_rate is not None
                    and econ_n is not None
                    and econ_n >= 30
                    and cohort >= 30
                ):
                    econ_gap = round(grad_rate - econ_rate, 2)
                    econ_cohort = int(econ_n)
            race_gap: float | None = None
            race_n = 0
            race_rates: list[float] = []
            for slice_row in grad_race.get(key, []):
                slice_rate = _clean(slice_row.get("grad_rate_midpt"))
                slice_n = _clean(slice_row.get("cohort_num"))
                if slice_rate is not None and slice_n is not None and slice_n >= 30:
                    race_rates.append(slice_rate)
            race_n = len(race_rates)
            if race_n >= 2:
                race_gap = round(max(race_rates) - min(race_rates), 2)
            year_rows.append(
                {
                    "state": state,
                    "leaid": leaid,
                    "district_name": name,
                    "year": year,
                    "enrollment": int(enrollment),
                    "funding_per_pupil": round(exp_total / enrollment),
                    "revenue_per_pupil": round(rev_total / enrollment),
                    "instruction_share_pct": (
                        round(100.0 * instr / exp_total, 2)
                        if instr is not None
                        else float("nan")
                    ),
                    "local_share_pct": (
                        round(100.0 * rev_local / rev_total, 2)
                        if rev_local is not None
                        else float("nan")
                    ),
                    "state_share_pct": (
                        round(100.0 * rev_state / rev_total, 2)
                        if rev_state is not None
                        else float("nan")
                    ),
                    "federal_share_pct": (
                        round(100.0 * rev_fed / rev_total, 2)
                        if rev_fed is not None
                        else float("nan")
                    ),
                    "grad_rate_pct": round(grad_rate, 2),
                    "cohort_num": int(cohort),
                    # Band from the rounded stored rate, so the band is
                    # reproducible from the committed CSV alone.
                    "poverty_rate_pct": round(poverty, 2),
                    "econ_gap_pct": econ_gap,
                    "econ_cohort_num": econ_cohort,
                    "race_gap_pct": race_gap,
                    "race_slices_n": race_n,
                    "funding_quintile": "",
                    "poverty_band": stats.poverty_band(round(poverty, 2)),
                }
            )
        y_counts["kept"] = len(year_rows)
        per_year_counts[str(year)] = y_counts
        rows.extend(year_rows)
    frame = pd.DataFrame(rows, columns=stats.PANEL_COLUMNS)
    if not frame.empty:
        frame = frame.sort_values(["year", "leaid"], kind="stable", ignore_index=True)
        # Funding quintiles within state-year (rule D2: n >= 30).
        for year, group in frame.groupby("year", sort=True):
            try:
                frame.loc[group.index, "funding_quintile"] = stats.funding_quintile(
                    group["funding_per_pupil"]
                )
            except ValueError:
                # Thin state-year: quintiles still assigned by rank for
                # the panel, but the state-year is excluded from the
                # quintile charts only (recorded, never a panel change).
                order = group["funding_per_pupil"].sort_values(kind="stable")
                n = len(order)
                ranks = pd.Series(range(n), index=order.index)
                frame.loc[group.index, "funding_quintile"] = (
                    (ranks * 5 // max(n, 1)) + 1
                ).map(lambda q: f"Q{int(q)}")
                excluded_quintile_years.append(f"{state}-{year} (n={n})")
    counts["excluded_quintile_years"] = excluded_quintile_years
    counts["kept_total"] = len(frame)
    return frame, counts


def build_summaries(panel: pd.DataFrame) -> pd.DataFrame:
    """Summaries table: state / state_year / year / poverty_band / quintile."""
    rows: list[dict[str, object]] = []

    def add(scope: str, level: str, frame: pd.DataFrame) -> None:
        rate, low, high = stats.cohort_weighted_rate(frame)
        rows.append(
            {
                "scope": scope,
                "grouping": scope,
                "level": level,
                "n_districts": len(frame),
                "n_cohort": int(frame["cohort_num"].sum()),
                "grad_rate_w_pct": round(rate, 4),
                "ci_low_pct": round(low, 4),
                "ci_high_pct": round(high, 4),
                "funding_per_pupil_median": float(frame["funding_per_pupil"].median()),
                "funding_per_pupil_mean": round(
                    float(frame["funding_per_pupil"].mean()), 2
                ),
            }
        )

    for state_code, frame in sorted(panel.groupby("state")):
        add("state", str(state_code), frame)
    for (state_code, year), frame in sorted(panel.groupby(["state", "year"])):
        add("state_year", f"{state_code}-{year}", frame)
    for year, frame in sorted(panel.groupby("year")):
        add("year", str(year), frame)
    for band, frame in sorted(panel.groupby("poverty_band")):
        add("poverty_band", str(band), frame)
    for quintile, frame in sorted(panel.groupby("funding_quintile")):
        add("funding_quintile", str(quintile), frame)
    table = pd.DataFrame(rows)
    scope_order = {
        "state": 0,
        "state_year": 1,
        "year": 2,
        "poverty_band": 3,
        "funding_quintile": 4,
    }
    table["_order"] = table["scope"].map(scope_order)
    table = table.sort_values(
        ["_order", "level"], kind="stable", ignore_index=True
    ).drop(columns=["_order"])
    return table


def build_inference(panel: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Inference table (7 rows) + OLS coefficient table."""
    panel = panel.copy()
    panel["state_year"] = panel["state"] + "-" + panel["year"].astype(str)
    r_pool, p_pool = stats.pearson_r(panel["funding_per_pupil"], panel["grad_rate_pct"])
    r_dm, p_dm = stats.demeaned_r(
        panel, "funding_per_pupil", "grad_rate_pct", "state_year"
    )
    funding_poverty_r, _ = stats.pearson_r(
        panel["funding_per_pupil"], panel["poverty_rate_pct"]
    )
    fitted = stats.ols_fit(panel)
    coef = float(fitted.params["funding_per_pupil_1000"])
    se = float(fitted.bse["funding_per_pupil_1000"])
    p_ols = float(fitted.pvalues["funding_per_pupil_1000"])
    ci_low, ci_high = fitted.conf_int().loc["funding_per_pupil_1000"]
    r2 = float(fitted.rsquared)
    adj_r2 = float(fitted.rsquared_adj)
    q5 = panel.loc[panel["funding_quintile"] == "Q5", "grad_rate_pct"]
    q1 = panel.loc[panel["funding_quintile"] == "Q1", "grad_rate_pct"]
    t_q = stats.ttest_two_sample(q5, q1)
    hi = panel.loc[panel["poverty_band"] == "High", "grad_rate_pct"]
    lo = panel.loc[panel["poverty_band"] == "Low", "grad_rate_pct"]
    t_pov = stats.ttest_two_sample(hi, lo)
    t_econ = stats.ttest_one_sample(panel["econ_gap_pct"].dropna())
    t_race = stats.ttest_one_sample(panel["race_gap_pct"].dropna())
    rows: list[dict[str, object]] = [
        {
            "test": "pearson_r_pooled",
            "statistic": round(r_pool, 6),
            "p_value": p_pool,
            "effect_size": round(r_pool, 6),
            "effect_label": "Pearson r (pooled)",
            "ci_low": float("nan"),
            "ci_high": float("nan"),
            "n": len(panel),
            "note": "Funding per pupil vs graduation rate, pooled over the panel.",
        },
        {
            "test": "pearson_r_demeaned",
            "statistic": round(r_dm, 6),
            "p_value": p_dm,
            "effect_size": round(r_dm, 6),
            "effect_label": "Pearson r (within-state-year demeaned)",
            "ci_low": float("nan"),
            "ci_high": float("nan"),
            "n": len(panel),
            "note": (
                "Headline association: both variables demeaned by state-year mean, "
                "because raw dollars are not comparable across states."
            ),
        },
        {
            "test": "ols_funding_per_1000",
            "statistic": round(coef / se, 4) if se else float("nan"),
            "p_value": p_ols,
            "effect_size": round(coef, 6),
            "effect_label": "OLS funding coefficient per $1,000 (HC1 SEs)",
            "ci_low": round(float(ci_low), 6),
            "ci_high": round(float(ci_high), 6),
            "n": len(panel),
            "note": (
                f"Cohort-weighted OLS with state + year fixed effects. "
                f"R2={r2:.4f}, adj R2={adj_r2:.4f}; funding-poverty "
                f"correlation r={funding_poverty_r:.3f}. Observational, "
                "not causal."
            ),
        },
        {
            "test": "ttest_q5_minus_q1",
            "statistic": round(t_q["statistic"], 4),
            "p_value": t_q["p_value"],
            "effect_size": round(t_q["effect_size"], 6),
            "effect_label": "Q5 minus Q1 mean graduation rate (pp)",
            "ci_low": round(t_q["ci_low"], 6),
            "ci_high": round(t_q["ci_high"], 6),
            "n": int(t_q["n"]),
            "note": "Welch two-sample t-test on district-level rates, quintiles within state-year.",
        },
        {
            "test": "ttest_high_minus_low_poverty",
            "statistic": round(t_pov["statistic"], 4),
            "p_value": t_pov["p_value"],
            "effect_size": round(t_pov["effect_size"], 6),
            "effect_label": "High minus Low poverty-band mean graduation rate (pp)",
            "ci_low": round(t_pov["ci_low"], 6),
            "ci_high": round(t_pov["ci_high"], 6),
            "n": int(t_pov["n"]),
            "note": "Welch two-sample t-test on district-level rates.",
        },
        {
            "test": "ttest_econ_gap_vs_0",
            "statistic": round(t_econ["statistic"], 4),
            "p_value": t_econ["p_value"],
            "effect_size": round(t_econ["effect_size"], 6),
            "effect_label": "Mean econ-disadvantaged gap (pp)",
            "ci_low": round(t_econ["ci_low"], 6),
            "ci_high": round(t_econ["ci_high"], 6),
            "n": int(t_econ["n"]),
            "note": "One-sample t-test of the mean econ gap against 0; district-years with a gap only.",
        },
        {
            "test": "ttest_race_gap_vs_0",
            "statistic": round(t_race["statistic"], 4),
            "p_value": t_race["p_value"],
            "effect_size": round(t_race["effect_size"], 6),
            "effect_label": "Mean race gap (pp)",
            "ci_low": round(t_race["ci_low"], 6),
            "ci_high": round(t_race["ci_high"], 6),
            "n": int(t_race["n"]),
            "note": "One-sample t-test of the mean race gap against 0; district-years with a gap only.",
        },
    ]
    inference = pd.DataFrame(rows)
    ols_rows: list[dict[str, object]] = []
    for term in fitted.params.index:
        label = (
            str(term)
            .replace("Intercept", "const")
            .replace("C(state)[T.", "state_")
            .replace("C(year)[T.", "year_")
            .replace("]", "")
        )
        ols_rows.append(
            {
                "term": label,
                "coef": round(float(fitted.params[term]), 6),
                "std_err": round(float(fitted.bse[term]), 6),
                "t_value": round(float(fitted.tvalues[term]), 4),
                "p_value": float(fitted.pvalues[term]),
                "ci_low": round(float(fitted.conf_int().loc[term, 0]), 6),
                "ci_high": round(float(fitted.conf_int().loc[term, 1]), 6),
            }
        )
    ols = pd.DataFrame(ols_rows)
    return inference, ols


def build_sqlite(panels: list[pd.DataFrame], db_path: Path) -> None:
    """Write the integer-scaled district_panel SQLite DB (19 columns)."""
    panel = pd.concat(panels, ignore_index=True)
    panel = panel.sort_values(["state", "year", "leaid"], kind="stable")
    frame = pd.DataFrame(
        {
            "state": panel["state"],
            "leaid": panel["leaid"],
            "year": panel["year"].astype(int),
            "enrollment": panel["enrollment"].astype(int),
            "funding_per_pupil": panel["funding_per_pupil"].astype(int),
            "revenue_per_pupil": panel["revenue_per_pupil"].astype(int),
            "instruction_share_bp": (panel["instruction_share_pct"] * 100)
            .round()
            .astype("Int64"),
            "local_share_bp": (panel["local_share_pct"] * 100).round().astype("Int64"),
            "state_share_bp": (panel["state_share_pct"] * 100).round().astype("Int64"),
            "federal_share_bp": (panel["federal_share_pct"] * 100)
            .round()
            .astype("Int64"),
            "grad_rate_bp": (panel["grad_rate_pct"] * 100).round().astype(int),
            "cohort_num": panel["cohort_num"].astype(int),
            "poverty_rate_bp": (panel["poverty_rate_pct"] * 100).round().astype(int),
            "econ_gap_bp": (panel["econ_gap_pct"] * 100).round().astype("Int64"),
            "econ_cohort_num": panel["econ_cohort_num"].astype("Int64"),
            "race_gap_bp": (panel["race_gap_pct"] * 100).round().astype("Int64"),
            "race_slices_n": panel["race_slices_n"].astype(int),
            "funding_quintile": panel["funding_quintile"],
            "poverty_band": panel["poverty_band"],
        }
    )
    if db_path.exists():
        db_path.unlink()
    with sqlite3.connect(db_path) as conn:
        frame.to_sql("district_panel", conn, index=False, if_exists="replace")
    if db_path.stat().st_size > MAX_FILE_BYTES:
        raise RuntimeError(f"SQLite DB exceeds 1 MB: {db_path.stat().st_size} bytes")


def _write_csv(frame: pd.DataFrame, path: Path, float_format: str) -> None:
    frame.to_csv(path, index=False, float_format=float_format)
    if path.stat().st_size > MAX_FILE_BYTES:
        raise RuntimeError(f"{path.name} exceeds 1 MB: {path.stat().st_size} bytes")


def build_downstream(panel: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """All derived CSVs from the combined panel (no network)."""
    panel = panel.sort_values(
        ["state", "year", "leaid"], kind="stable", ignore_index=True
    )
    equity = panel.loc[
        panel["econ_gap_pct"].notna() | panel["race_gap_pct"].notna(),
        [
            "state",
            "leaid",
            "year",
            "econ_gap_pct",
            "econ_cohort_num",
            "race_gap_pct",
            "race_slices_n",
        ],
    ].sort_values(["state", "year", "leaid"], kind="stable", ignore_index=True)
    summaries = build_summaries(panel)
    inference, ols = build_inference(panel)
    metrics = classify.fit_all(panel)
    fairness_rows: list[pd.DataFrame] = []
    omitted_bands: list[str] = []
    for variant in classify.VARIANTS:
        for model in classify.MODELS:
            test_frame, y_test, y_pred = classify.predict_test(panel, variant, model)
            try:
                table = fairness.fairness_table(
                    test_frame, y_test, y_pred, model, variant
                )
            except ValueError:
                continue
            fairness_rows.append(table)
            present = set(table["poverty_band"])
            for band in fairness.BAND_ORDER:
                band_n = int((test_frame["poverty_band"] == band).sum())
                if band not in present:
                    omitted_bands.append(f"{model}/{variant}/{band} (n={band_n})")
    fairness_table = pd.concat(fairness_rows, ignore_index=True)
    return {
        "equity_gaps": equity,
        "summaries": summaries,
        "inference": inference,
        "ols_results": ols,
        "classifier_metrics": metrics,
        "fairness": fairness_table,
        "_omitted_fairness_bands": pd.DataFrame({"omitted": omitted_bands}),
    }


def write_downstream(
    derived: dict[str, pd.DataFrame], panels: list[pd.DataFrame]
) -> None:
    """Write derived CSVs + SQLite from the panel frames."""
    _write_csv(derived["equity_gaps"], PROCESSED / "equity_gaps.csv", "%.2f")
    _write_csv(derived["summaries"], PROCESSED / "summaries.csv", "%.4f")
    _write_csv(derived["inference"], PROCESSED / "inference.csv", "%.6f")
    _write_csv(derived["ols_results"], PROCESSED / "ols_results.csv", "%.6f")
    _write_csv(
        derived["classifier_metrics"], PROCESSED / "classifier_metrics.csv", "%.6f"
    )
    _write_csv(derived["fairness"], PROCESSED / "fairness.csv", "%.6f")
    build_sqlite(panels, PROCESSED / "district_panel.sqlite")


def verify_sql(panel: pd.DataFrame, summaries: pd.DataFrame) -> None:
    """Verify the 5 canonical SQL queries against the CSV summaries."""
    results = run_queries(PROCESSED / "district_panel.sqlite")
    counts = results["panel_by_state"].set_index("state")["n"]
    for state_code, frame in panel.groupby("state"):
        assert int(counts[state_code]) == len(frame), f"SQL count mismatch {state_code}"
    funding = results["funding_by_state"].set_index("state")["mean_funding_per_pupil"]
    state_rows = summaries[summaries["scope"] == "state"].set_index("level")
    for state_code in panel["state"].unique():
        diff = abs(
            float(funding[state_code])
            - float(state_rows.loc[state_code, "funding_per_pupil_mean"])
        )
        assert diff <= 1.0, f"SQL funding mismatch {state_code}: {diff}"
    band_rows = summaries[summaries["scope"] == "poverty_band"].set_index("level")
    sql_bands = results["grad_by_poverty_band"].set_index("poverty_band")[
        "grad_rate_w_pct"
    ]
    for band in sql_bands.index:
        diff = abs(
            float(sql_bands[band]) - float(band_rows.loc[band, "grad_rate_w_pct"])
        )
        assert diff <= 0.01, f"SQL band rate mismatch {band}: {diff}"
    quint_rows = summaries[summaries["scope"] == "funding_quintile"].set_index("level")
    sql_q = results["grad_by_quintile"].set_index("funding_quintile")["grad_rate_w_pct"]
    for quintile in sql_q.index:
        diff = abs(
            float(sql_q[quintile]) - float(quint_rows.loc[quintile, "grad_rate_w_pct"])
        )
        assert diff <= 0.01, f"SQL quintile rate mismatch {quintile}: {diff}"


def load_panels() -> list[pd.DataFrame]:
    """Load the 6 committed per-state panel CSVs."""
    panels = []
    for code in STATES:
        path = PROCESSED / f"panel_{code.lower()}.csv"
        panels.append(pd.read_csv(path, dtype={"leaid": str}))
    return panels


def synthetic_panel() -> pd.DataFrame:
    """Clearly-marked synthetic fallback panel (seed 42, plan §3)."""
    rng = np.random.default_rng(42)
    rows: list[dict[str, object]] = []
    state_names = {
        "CA": "California",
        "TX": "Texas",
        "NY": "New York",
        "FL": "Florida",
        "MA": "Massachusetts",
        "WY": "Wyoming",
    }
    for state_code, fips in STATES.items():
        for district in range(40):
            leaid = f"{fips}{district:05d}"
            base_funding = float(
                np.clip(rng.lognormal(np.log(13500), 0.28), 6000, 30000)
            )
            base_poverty = float(np.clip(rng.beta(2.2, 8) * 100, 2, 45))
            base_enrol = float(np.clip(rng.lognormal(np.log(2500), 0.9), 100, 60000))
            for year in YEARS:
                funding = float(
                    np.clip(base_funding * rng.lognormal(0, 0.05), 6000, 30000)
                )
                poverty = float(np.clip(base_poverty + rng.normal(0, 1.5), 2, 45))
                enrol = int(np.clip(base_enrol * rng.lognormal(0, 0.03), 100, 60000))
                grad = float(
                    np.clip(
                        84
                        + 0.35 * (funding - 13500) / 1000
                        - 0.45 * poverty
                        + rng.normal(0, 3),
                        60,
                        99,
                    )
                )
                cohort = max(30, round(enrol * 0.07))
                local = float(np.clip(rng.normal(45, 12), 0, 90))
                state_share = float(np.clip(rng.normal(45, 12), 0, 90))
                federal = float(np.clip(100 - local - state_share, 0, 90))
                rows.append(
                    {
                        "state": state_code,
                        "leaid": leaid,
                        "district_name": f"{state_names[state_code]} District {district + 1}",
                        "year": year,
                        "enrollment": enrol,
                        "funding_per_pupil": round(funding),
                        "revenue_per_pupil": round(funding * 1.08),
                        "instruction_share_pct": round(
                            float(np.clip(rng.normal(60, 5), 40, 80)), 2
                        ),
                        "local_share_pct": round(local, 2),
                        "state_share_pct": round(state_share, 2),
                        "federal_share_pct": round(federal, 2),
                        "grad_rate_pct": round(grad, 2),
                        "cohort_num": cohort,
                        "poverty_rate_pct": round(poverty, 2),
                        # Sign follows the §3.1 definition (all minus
                        # econ-disadvantaged, positive = all higher):
                        # the plan's §3 synthetic line lists N(-8, 3),
                        # which contradicts that definition, so +8 is used.
                        "econ_gap_pct": round(
                            float(np.clip(rng.normal(8, 3), 0, 25)), 2
                        ),
                        "econ_cohort_num": max(30, round(cohort * 0.4)),
                        "race_gap_pct": round(
                            float(np.clip(rng.normal(6, 3), 0, 20)), 2
                        ),
                        "race_slices_n": int(rng.integers(2, 6)),
                        "funding_quintile": "",
                        "poverty_band": stats.poverty_band(round(poverty, 2)),
                    }
                )
    frame = pd.DataFrame(rows, columns=stats.PANEL_COLUMNS)
    for (state_code, year), group in frame.groupby(["state", "year"], sort=True):
        frame.loc[group.index, "funding_quintile"] = stats.funding_quintile(
            group["funding_per_pupil"]
        )
    return frame.sort_values(
        ["state", "year", "leaid"], kind="stable", ignore_index=True
    )


def _write_data_source(
    counts: dict[str, dict[str, object]],
    total: int,
    synthetic: bool,
    notes: list[str],
) -> None:
    record: dict[str, object] = {
        "source": "Urban Institute Education Data Portal",
        "portal_base_url": "https://educationdata.urban.org/api/v1/",
        "endpoints": ENDPOINTS,
        "states": STATES,
        "years": YEARS,
        "access_date": ACCESS_DATE,
        "synthetic": synthetic,
        "total_district_years": total,
        "per_state_year": counts,
        "notes": notes,
    }
    if synthetic:
        record["seed"] = 42
    (DATA / "data_source.json").write_text(json.dumps(record, indent=2) + "\n")


def run_live(use_cache: bool) -> None:
    """Fetch (or resume from cache) and rebuild everything."""
    PROCESSED.mkdir(parents=True, exist_ok=True)
    RAW.mkdir(parents=True, exist_ok=True)
    panels: list[pd.DataFrame] = []
    counts: dict[str, dict[str, object]] = {}
    notes: list[str] = []
    failed = False
    for state_code, fips in STATES.items():
        panel_path = PROCESSED / f"panel_{state_code.lower()}.csv"
        if use_cache and panel_path.exists():
            frame = pd.read_csv(panel_path, dtype={"leaid": str})
            years_present = sorted(frame["year"].unique().tolist())
            if years_present == YEARS and len(frame) > 0:
                panels.append(frame)
                counts[state_code] = {"cached": True, "kept_total": len(frame)}
                print(f"{state_code}: resumed from cache ({len(frame)} rows)")
                continue
        print(f"{state_code}: fetching 5 years x 4 endpoints ...", flush=True)
        fetched: dict[int, dict[str, list[dict[str, object]]]] = {}
        try:
            for year in YEARS:
                fetched[year] = fetch_state_year(fips, year)
        except (RuntimeError, requests.exceptions.RequestException) as exc:
            print(f"{state_code}: fetch failed: {exc}")
            failed = True
            break
        frame, state_counts = build_state_panel(state_code, fetched)
        _write_csv(frame, panel_path, "%.2f")
        panels.append(frame)
        counts[state_code] = state_counts
        per_year_rec = cast(
            dict[str, dict[str, object]], state_counts.get("per_year", {})
        )
        kept_2015 = per_year_rec.get("2015", {})
        print(
            f"{state_code}: kept {len(frame)} district-years "
            f"(2015 kept {kept_2015.get('kept', 'n/a')})"
        )
        if state_code == "WY":
            notes.append(
                f"WY 2015 complete-district count (rule D2): "
                f"{kept_2015.get('kept', 'n/a')} (threshold 30)."
            )
    if failed:
        print("Live fetch failed — building the synthetic fallback (seed 42).")
        panel = synthetic_panel()
        RAW.mkdir(parents=True, exist_ok=True)
        panel.to_csv(RAW / "panel_synthetic.csv", index=False, float_format="%.2f")
        panels = [panel[panel["state"] == code].copy() for code in STATES]
        for code, frame in zip(STATES, panels):
            _write_csv(frame, PROCESSED / f"panel_{code.lower()}.csv", "%.2f")
        counts = {"synthetic": {"seed": 42, "kept_total": len(panel)}}
        notes.append(
            "Synthetic fallback data (seed 42): the Urban portal was unreachable."
        )
        combined = panel
        derived = build_downstream(combined)
        write_downstream(derived, panels)
        verify_sql(combined, derived["summaries"])
        _write_data_source(counts, len(panel), True, notes)
        print(f"Synthetic panel written: {len(panel)} district-years.")
        return
    combined = pd.concat(panels, ignore_index=True)
    derived = build_downstream(combined)
    write_downstream(derived, panels)
    verify_sql(combined, derived["summaries"])
    for state_code in STATES:
        state_counts = counts.get(state_code, {})
        excluded = state_counts.get("excluded_quintile_years", [])
        if excluded:
            notes.append(f"Quintile-chart exclusions (rule D2): {excluded}")
        per_year = state_counts.get("per_year", {})
        if isinstance(per_year, dict):
            for year, y_counts in per_year.items():
                if isinstance(y_counts, dict) and y_counts.get("kept") == 0:
                    notes.append(
                        f"{state_code}-{year} absent from the panel: the "
                        "portal returns 0 EDFacts grad-rate rows for that "
                        "state-year, so no complete district-years exist."
                    )
    omitted = derived["_omitted_fairness_bands"]["omitted"].tolist()
    if omitted:
        notes.append(f"Fairness bands omitted (rule D5, n < 30): {omitted}")
    _write_data_source(counts, len(combined), False, notes)
    print(f"Live panel complete: {len(combined)} district-years.")


def run_offline() -> None:
    """Rebuild everything downstream of the committed panel (no network)."""
    panels = load_panels()
    combined = pd.concat(panels, ignore_index=True)
    derived = build_downstream(combined)
    write_downstream(derived, panels)
    verify_sql(combined, derived["summaries"])
    print(f"Offline rebuild complete: {len(combined)} district-years.")


def main() -> None:
    """CLI entry point: --live | --offline | --use-cache."""
    parser = argparse.ArgumentParser(description="Day 27 data pipeline")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--live", action="store_true")
    group.add_argument("--offline", action="store_true")
    group.add_argument("--use-cache", action="store_true")
    args = parser.parse_args()
    if args.offline:
        run_offline()
    else:
        run_live(use_cache=args.use_cache)


if __name__ == "__main__":
    main()
