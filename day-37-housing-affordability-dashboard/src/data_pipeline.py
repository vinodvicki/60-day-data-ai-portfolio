"""Day 37 — Housing Affordability Dashboard: data pipeline.

Live mode downloads the verified public files (research brief §2, URLs
verbatim; no key, no scraping), asserts the documented anchors, writes
the four committed raw/slim extracts, then builds every processed CSV
FROM THE EXTRACTS RE-READ FROM DISK, so the offline rebuild from the
committed extracts is byte-identical by construction.

Sources: Zillow Research ZHVI/ZORI (attribution required, not CC);
U.S. Census Bureau ACS 1-year table-based summary files (public
domain); FHFA House Price Index (federal, attribution). There is no
state-level ZORI file: state rent is ACS median gross rent, metro rent
is ZORI — different concepts, never averaged or spliced (plan §3).

The 13 large downloads (2 metro CSVs, FHFA master, 10 ACS .dat files)
are git-ignored by exact path AND must be deleted before
``orchestrator validate`` (its data-size check ignores .gitignore).

CLI:
    python src/data_pipeline.py              # live download -> CSVs
    python src/data_pipeline.py --offline    # rebuild from extracts
    python src/data_pipeline.py --use-cache  # alias of --offline
    python src/data_pipeline.py --synthetic  # labelled fallback, seed 42
        (refuses to clobber live outputs unless --output-dir is given)
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import sys
import time
from datetime import date
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import requests

try:
    from src import affordability_metrics as am
except ImportError:  # pragma: no cover - direct script execution
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from src import affordability_metrics as am

ZHVI_STATE_URL: str = (
    "https://files.zillowstatic.com/research/public_csvs/zhvi/"
    "State_zhvi_uc_sfrcondo_tier_0.33_0.67_sm_sa_month.csv"
)
ZHVI_METRO_URL: str = (
    "https://files.zillowstatic.com/research/public_csvs/zhvi/"
    "Metro_zhvi_uc_sfrcondo_tier_0.33_0.67_sm_sa_month.csv"
)
ZORI_METRO_URL: str = (
    "https://files.zillowstatic.com/research/public_csvs/zori/"
    "Metro_zori_uc_sfrcondomfr_sm_month.csv"
)
ACS_URL_TEMPLATE: str = (
    "https://www2.census.gov/programs-surveys/acs/summary_file/{year}/"
    "table-based-SF/data/1YRData/acsdt1y{year}-{table}.dat"
)
FHFA_URL: str = "https://www.fhfa.gov/hpi/download/monthly/hpi_master.csv"
USER_AGENT: str = "Mozilla/5.0 (Day 37 housing affordability portfolio build)"

# Anchor values from the 2026-12-14 probe (brief §8). Zillow/FHFA values
# revise; counts are asserted exactly, values within a drift tolerance
# and reported, never forced.
ANCHORS: dict[str, Any] = {
    "zhvi_state_rows": 51,
    "zhvi_state_months": ("2000-03-31", "2026-10-31", 320),
    "ca_zhvi_2026_10": 760_612.0,
    "wv_zhvi_2026_10": 175_778.0,
    "zori_metro_rows": 754,
    "zhvi_metro_rows": 895,
    "us_zori_2026_10": 1_913.0,
    "us_zhvi_2026_10": 364_288.0,
    "acs_state_rows_incl_pr": 52,
    "al_2024_income": 66_659,
    "al_2024_rent": 1_077,
    "fhfa_purchase_only_state_rows": 7_293,
    "fhfa_all_transactions_state_rows": 10_557,
}
DRIFT_TOLERANCE: float = 0.05  # 5% on revisable Zillow anchor values

DOWNLOAD_FILES: tuple[str, ...] = (
    "zhvi_metro_full.csv",
    "zori_metro_full.csv",
    "fhfa_hpi_master.csv",
) + tuple(
    f"acsdt1y{year}-{table}.dat"
    for year in am.PANEL_YEARS
    for table in ("b19013", "b25064")
)
PROCESSED_FILES: tuple[str, ...] = (
    "state_affordability_annual.csv",
    "state_zhvi_trend_annual.csv",
    "national_trend_indexed.csv",
    "metro_price_to_rent_monthly.csv",
    "metro_price_to_rent_latest.csv",
    "fhfa_growth_crosscheck.csv",
    "join_audit.csv",
)
MONEY_COLS: frozenset[str] = frozenset(
    {
        "zhvi_annual_mean_usd",
        "zhvi_dec_usd",
        "acs_median_hh_income_usd",
        "acs_income_moe_usd",
        "acs_median_gross_rent_usd",
        "acs_gross_rent_moe_usd",
        "median_state_zhvi_usd",
        "median_state_income_usd",
        "median_state_gross_rent_usd",
        "us_zhvi_annual_mean_usd",
        "us_zori_annual_mean_usd",
        "zhvi_usd",
        "zori_usd",
    }
)


def project_root() -> Path:
    """Day folder root, resolved from this file (never from cwd alone)."""
    return Path(__file__).resolve().parents[1]


def fetch(url: str, attempts: int = 3) -> bytes:
    """One download with retry/backoff; stop after 3 failed attempts."""
    last_error: Exception | None = None
    for attempt in range(attempts):
        try:
            response = requests.get(
                url, headers={"User-Agent": USER_AGENT}, timeout=120
            )
            response.raise_for_status()
            return bytes(response.content)
        except requests.RequestException as error:  # pragma: no cover
            last_error = error
            if attempt < attempts - 1:
                time.sleep(2**attempt)
    raise RuntimeError(f"download failed after {attempts} attempts: {url}") from (
        last_error
    )


def _sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _check_close(label: str, actual: float, anchor: float) -> None:
    if abs(actual / anchor - 1.0) > DRIFT_TOLERANCE:
        raise AssertionError(
            f"anchor drift beyond {DRIFT_TOLERANCE:.0%}: {label} "
            f"actual={actual:,.2f} anchor={anchor:,.2f}"
        )


def _month_cols(frame: pd.DataFrame) -> list[str]:
    return [c for c in frame.columns if len(c) == 10 and c[4] == "-"]


def _audit_header(meta: dict[str, int]) -> str:
    """Comment header carrying live-join counts into a slim extract.

    The offline rebuild reads only the committed extracts (plan §4), so
    live-only join facts (PR drop, metro unmatched count) travel inside
    the extract they describe; ``data/README.md`` documents this.
    """
    pairs = ";".join(f"{key}={meta[key]}" for key in sorted(meta))
    return f"# audit: {pairs}\n"


def read_audit_header(path: Path) -> dict[str, int]:
    """Parse the ``# audit:`` header of a slim extract ({} if absent)."""
    with path.open(encoding="utf-8") as handle:
        first = handle.readline().strip()
    if not first.startswith("# audit:"):
        return {}
    meta: dict[str, int] = {}
    for pair in first.removeprefix("# audit:").split(";"):
        key, _, value = pair.strip().partition("=")
        if key:
            meta[key] = int(value)
    return meta


def write_csv(frame: pd.DataFrame, path: Path) -> Path:
    """Deterministic CSV write: money 2dp, ratios/indexes 6dp, LF only."""
    out = frame.copy()
    for column in out.columns:
        if column in MONEY_COLS:
            out[column] = out[column].map(
                lambda v: "" if pd.isna(v) else f"{float(v):.2f}"
            )
        elif pd.api.types.is_float_dtype(out[column]):
            out[column] = out[column].map(
                lambda v: "" if pd.isna(v) else f"{float(v):.6f}"
            )
        elif pd.api.types.is_bool_dtype(out[column]):
            out[column] = out[column].map(lambda v: "true" if v else "false")
    path.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(path, index=False, lineterminator="\n")
    return path


# ----------------------------------------------------------------------
# Slim-extract builders (live mode only; each asserts its anchors)
# ----------------------------------------------------------------------


def build_acs_slim(payloads: dict[tuple[int, str], bytes]) -> pd.DataFrame:
    """ACS state rows 2021-2025 from the ten .dat downloads (PR dropped)."""
    rows: list[dict[str, Any]] = []
    for year in am.PANEL_YEARS:
        income = pd.read_csv(
            io.BytesIO(payloads[(year, "b19013")]),
            sep="|",
            dtype={"GEO_ID": str},
        )
        rent = pd.read_csv(
            io.BytesIO(payloads[(year, "b25064")]),
            sep="|",
            dtype={"GEO_ID": str},
        )
        inc = income[income["GEO_ID"].str.startswith("0400000US")].copy()
        ren = rent[rent["GEO_ID"].str.startswith("0400000US")].copy()
        assert len(inc) == ANCHORS["acs_state_rows_incl_pr"], (year, len(inc))
        assert len(ren) == ANCHORS["acs_state_rows_incl_pr"], (year, len(ren))
        merged = inc.merge(ren, on="GEO_ID", how="inner", validate="one_to_one")
        assert len(merged) == 52, (year, len(merged))
        merged["fips"] = merged["GEO_ID"].str[-2:]
        merged = merged[merged["fips"] != "72"]  # Puerto Rico: stated drop
        assert len(merged) == 51, (year, len(merged))
        for record in merged.to_dict("records"):
            abbr = am.ABBR_BY_FIPS[str(record["fips"])]
            rows.append(
                {
                    "year": year,
                    "state": am.NAME_BY_ABBR[abbr],
                    "state_abbr": abbr,
                    "fips": str(record["fips"]),
                    "median_hh_income_usd": int(record["B19013_E001"]),
                    "income_moe_usd": int(record["B19013_M001"]),
                    "median_gross_rent_usd": int(record["B25064_E001"]),
                    "gross_rent_moe_usd": int(record["B25064_M001"]),
                }
            )
    slim = (
        pd.DataFrame(rows)
        .sort_values(["year", "state_abbr"], kind="mergesort")
        .reset_index(drop=True)
    )
    al_2024 = slim[(slim["year"] == 2024) & (slim["state_abbr"] == "AL")].iloc[0]
    assert int(al_2024["median_hh_income_usd"]) == ANCHORS["al_2024_income"]
    assert int(al_2024["median_gross_rent_usd"]) == ANCHORS["al_2024_rent"]
    return slim


def build_metro_slim(
    zhvi_payload: bytes, zori_payload: bytes
) -> tuple[pd.DataFrame, dict[str, int]]:
    """U.S. + top-25 metros by ZHVI SizeRank present in both files.

    Joined on RegionID only; unmatched counts returned for the audit.
    Months restricted to the ZORI window (2015-01 onward).
    """
    zhvi = pd.read_csv(io.BytesIO(zhvi_payload))
    zori = pd.read_csv(io.BytesIO(zori_payload))
    assert len(zhvi) == ANCHORS["zhvi_metro_rows"], len(zhvi)
    assert len(zori) == ANCHORS["zori_metro_rows"], len(zori)
    months = _month_cols(zori)
    assert months[0] == "2015-01-31" and months[-1] == "2026-10-31", months[-1]
    zhvi_ids = set(zhvi["RegionID"].astype(int))
    zori_ids = set(zori["RegionID"].astype(int))
    meta = {
        "zhvi_metro_rows": len(zhvi),
        "zori_metro_rows": len(zori),
        "region_ids_in_both": len(zhvi_ids & zori_ids),
        "zhvi_only_ids": len(zhvi_ids - zori_ids),
        "zori_only_ids": len(zori_ids - zhvi_ids),
    }
    us_zhvi = float(zhvi.loc[zhvi["RegionName"] == "United States", months[-1]].iloc[0])
    us_zori = float(zori.loc[zori["RegionName"] == "United States", months[-1]].iloc[0])
    _check_close("U.S. ZHVI 2026-10", us_zhvi, ANCHORS["us_zhvi_2026_10"])
    _check_close("U.S. ZORI 2026-10", us_zori, ANCHORS["us_zori_2026_10"])
    candidates = zhvi[
        (zhvi["RegionType"] == "msa") & (zhvi["RegionID"].isin(zori_ids))
    ].sort_values(["SizeRank", "RegionID"], kind="mergesort")
    selected = pd.concat(
        [zhvi[zhvi["RegionType"] == "country"], candidates.head(25)],
        ignore_index=True,
    )
    assert len(selected) == 26, len(selected)
    meta["metros_selected"] = 25
    meta["top25_max_size_rank"] = int(candidates.head(25)["SizeRank"].max())
    zori_by_id = zori.set_index("RegionID")
    rows: list[dict[str, Any]] = []
    for record in selected.to_dict("records"):
        region_id = int(record["RegionID"])
        for month in months:
            rows.append(
                {
                    "region_id": region_id,
                    "metro": str(record["RegionName"]),
                    "size_rank": int(record["SizeRank"]),
                    "is_us": str(record["RegionType"]) == "country",
                    "month": month[:7],
                    "zhvi_usd": round(float(record[month]), 2),
                    "zori_usd": round(float(zori_by_id.loc[region_id, month]), 2),
                }
            )
    slim = (
        pd.DataFrame(rows)
        .sort_values(["size_rank", "region_id", "month"], kind="mergesort")
        .reset_index(drop=True)
    )
    assert slim[["zhvi_usd", "zori_usd"]].notna().all().all()
    return slim, meta


def build_fhfa_slim(payload: bytes) -> tuple[pd.DataFrame, dict[str, int]]:
    """State quarterly HPI slim, 2000Q1+, both flavours, basis labelled.

    Purchase-only state rows carry ``index_sa``; all-transactions state
    rows carry only ``index_nsa`` (measured 2026-12-14). The basis is
    recorded per row and never mixed within a series (plan §11.3).
    """
    master = pd.read_csv(io.BytesIO(payload), low_memory=False)
    state = master[
        (master["hpi_type"] == "traditional")
        & (master["level"] == "State")
        & (master["frequency"] == "quarterly")
    ].copy()
    counts = state.groupby("hpi_flavor").size().to_dict()
    assert (
        counts.get("purchase-only") == ANCHORS["fhfa_purchase_only_state_rows"]
    ), counts
    assert (
        counts.get("all-transactions") == ANCHORS["fhfa_all_transactions_state_rows"]
    ), counts
    assert state["place_id"].nunique() == 51
    state = state[state["hpi_flavor"].isin(["purchase-only", "all-transactions"])]
    state = state[state["yr"] >= 2000].copy()
    state["index_basis"] = np.where(state["index_sa"].notna(), "SA", "NSA")
    state["index_value"] = state["index_sa"].fillna(state["index_nsa"])
    assert state["index_value"].notna().all()
    # One basis per flavour, never mixed within a series.
    bases = state.groupby("hpi_flavor")["index_basis"].unique()
    assert all(len(v) == 1 for v in bases), bases
    slim = pd.DataFrame(
        {
            "state": state["place_name"].astype(str),
            "state_abbr": state["place_id"].astype(str),
            "flavour": state["hpi_flavor"].astype(str),
            "year": state["yr"].astype(int),
            "quarter": state["period"].astype(int),
            "index_value": state["index_value"].astype(float).round(3),
            "index_basis": state["index_basis"].astype(str),
        }
    )
    slim = slim.sort_values(
        ["flavour", "state_abbr", "year", "quarter"], kind="mergesort"
    ).reset_index(drop=True)
    meta = {
        "fhfa_purchase_only_state_rows": int(counts["purchase-only"]),
        "fhfa_all_transactions_state_rows": int(counts["all-transactions"]),
        "fhfa_slim_rows": len(slim),
        "fhfa_latest_year": int(slim["year"].max()),
        "fhfa_latest_quarter": int(
            slim[slim["year"] == slim["year"].max()]["quarter"].max()
        ),
    }
    return slim, meta


def assert_zhvi_state(payload: bytes) -> pd.DataFrame:
    """Anchor asserts for the committed ZHVI state file."""
    frame = pd.read_csv(io.BytesIO(payload))
    assert len(frame) == ANCHORS["zhvi_state_rows"], len(frame)
    months = _month_cols(frame)
    first, last, count = ANCHORS["zhvi_state_months"]
    assert (months[0], months[-1], len(months)) == (first, last, count), (
        months[0],
        months[-1],
        len(months),
    )
    assert set(frame["RegionName"]) == set(am.ABBR_BY_NAME)
    ca = float(frame.loc[frame["RegionName"] == "California", last].iloc[0])
    wv = float(frame.loc[frame["RegionName"] == "West Virginia", last].iloc[0])
    _check_close("CA ZHVI 2026-10", ca, ANCHORS["ca_zhvi_2026_10"])
    _check_close("WV ZHVI 2026-10", wv, ANCHORS["wv_zhvi_2026_10"])
    assert frame[last].notna().all()
    return frame


# ----------------------------------------------------------------------
# Processed builders (shared by live and offline; extracts only)
# ----------------------------------------------------------------------


def read_extracts(root: Path) -> dict[str, pd.DataFrame]:
    """Read the four committed raw/slim extracts."""
    raw = root / "data" / "raw"
    return {
        "zhvi_state": pd.read_csv(raw / "zhvi_state_monthly.csv"),
        "acs": pd.read_csv(raw / "acs_state_income_rent_2021_2025.csv", comment="#"),
        "metro": pd.read_csv(raw / "metro_zhvi_zori_slim.csv", comment="#"),
        "fhfa": pd.read_csv(raw / "fhfa_state_hpi_slim.csv", comment="#"),
    }


def build_panel(trend: pd.DataFrame, acs: pd.DataFrame) -> pd.DataFrame:
    """255-row state affordability panel, 51 states x 2021-2025."""
    annual = trend[(trend["year"].isin(am.PANEL_YEARS)) & (~trend["is_partial_year"])][
        ["state", "state_abbr", "year", "zhvi_annual_mean_usd", "zhvi_dec_usd"]
    ]
    acs_cols = acs.rename(
        columns={
            "median_hh_income_usd": "acs_median_hh_income_usd",
            "income_moe_usd": "acs_income_moe_usd",
            "median_gross_rent_usd": "acs_median_gross_rent_usd",
            "gross_rent_moe_usd": "acs_gross_rent_moe_usd",
        }
    )[
        [
            "state_abbr",
            "year",
            "acs_median_hh_income_usd",
            "acs_income_moe_usd",
            "acs_median_gross_rent_usd",
            "acs_gross_rent_moe_usd",
        ]
    ]
    panel = annual.merge(
        acs_cols, on=["state_abbr", "year"], how="inner", validate="one_to_one"
    )
    assert len(panel) == 255, len(panel)
    panel = am.add_state_ratios(panel)
    panel = panel.sort_values(["year", "state_abbr"], kind="mergesort").reset_index(
        drop=True
    )
    return panel[
        [
            "state",
            "state_abbr",
            "year",
            "zhvi_annual_mean_usd",
            "zhvi_dec_usd",
            "acs_median_hh_income_usd",
            "acs_income_moe_usd",
            "acs_median_gross_rent_usd",
            "acs_gross_rent_moe_usd",
            "price_to_income",
            "rent_to_income_pct",
            "price_to_rent_state",
        ]
    ]


def build_national(
    trend: pd.DataFrame, panel: pd.DataFrame, metro: pd.DataFrame
) -> pd.DataFrame:
    """Median-of-51-states trend (2021-2025 ratios inputs) + U.S. ZHVI/ZORI.

    Median-state columns are not population-weighted and not a U.S.
    estimate; the genuine U.S. aggregates are the ``us_*`` columns from
    the ZHVI/ZORI metro-file U.S. rows (plan §3.7).
    """
    years = list(range(2015, 2026))
    median_zhvi = (
        trend[trend["year"].isin(years)]
        .groupby("year")["zhvi_annual_mean_usd"]
        .median()
    )
    median_income = panel.groupby("year")["acs_median_hh_income_usd"].median()
    median_rent = panel.groupby("year")["acs_median_gross_rent_usd"].median()
    us = metro[metro["is_us"]].copy()
    us["year"] = us["month"].str.slice(0, 4).astype(int)
    us_annual = (
        us[us["year"].isin(years)].groupby("year")[["zhvi_usd", "zori_usd"]].mean()
    )
    rows: list[dict[str, Any]] = []
    for year in years:
        rows.append(
            {
                "year": year,
                "median_state_zhvi_usd": float(median_zhvi[year]),
                "median_state_income_usd": (
                    float(median_income[year]) if year in median_income else np.nan
                ),
                "median_state_gross_rent_usd": (
                    float(median_rent[year]) if year in median_rent else np.nan
                ),
                "zhvi_index_2021": am.index_to_base(
                    float(median_zhvi[year]), float(median_zhvi[2021])
                ),
                "income_index_2021": (
                    am.index_to_base(
                        float(median_income[year]), float(median_income[2021])
                    )
                    if year in median_income
                    else np.nan
                ),
                "rent_index_2021": (
                    am.index_to_base(float(median_rent[year]), float(median_rent[2021]))
                    if year in median_rent
                    else np.nan
                ),
                "us_zhvi_annual_mean_usd": float(us_annual.loc[year, "zhvi_usd"]),
                "us_zori_annual_mean_usd": float(us_annual.loc[year, "zori_usd"]),
            }
        )
    return pd.DataFrame(rows)


def build_metro_monthly(metro: pd.DataFrame) -> pd.DataFrame:
    """Monthly metro price-to-rent (ZHVI / 12 x ZORI), U.S. + top 25."""
    out = metro.copy()
    out["price_to_rent"] = [
        am.price_to_rent(z, r)
        for z, r in zip(out["zhvi_usd"], out["zori_usd"], strict=True)
    ]
    out = out.sort_values(
        ["size_rank", "region_id", "month"], kind="mergesort"
    ).reset_index(drop=True)
    return out[
        [
            "region_id",
            "metro",
            "size_rank",
            "month",
            "zhvi_usd",
            "zori_usd",
            "price_to_rent",
        ]
    ]


def build_metro_latest(monthly: pd.DataFrame) -> pd.DataFrame:
    """Latest-month metro ranking (25 ranked; U.S. unranked, last)."""
    latest_month = str(monthly["month"].max())
    first = monthly[monthly["month"] == "2015-01"].set_index("region_id")[
        "price_to_rent"
    ]
    latest = monthly[monthly["month"] == latest_month].copy()
    latest["latest_month"] = latest_month
    latest["price_to_rent_2015_01"] = latest["region_id"].map(first)
    latest["change_since_2015_pct"] = [
        am.growth_pct(float(a), float(b))
        for a, b in zip(
            latest["price_to_rent_2015_01"], latest["price_to_rent"], strict=True
        )
    ]
    metros = latest[latest["metro"] != "United States"].sort_values(
        ["price_to_rent", "metro"], ascending=[False, True], kind="mergesort"
    )
    metros = metros.assign(rank=range(1, len(metros) + 1))
    us = latest[latest["metro"] == "United States"].assign(rank=np.nan)
    out = pd.concat([metros, us], ignore_index=True)
    out["rank"] = out["rank"].map(lambda v: "" if pd.isna(v) else str(int(v)))
    return out[
        [
            "rank",
            "region_id",
            "metro",
            "size_rank",
            "latest_month",
            "zhvi_usd",
            "zori_usd",
            "price_to_rent",
            "price_to_rent_2015_01",
            "change_since_2015_pct",
        ]
    ]


def build_fhfa_crosscheck(fhfa: pd.DataFrame, trend: pd.DataFrame) -> pd.DataFrame:
    """FHFA vs ZHVI annual-mean growth, 51 states x 2 flavours (102 rows)."""
    fhfa_annual = fhfa.groupby(
        ["flavour", "state", "state_abbr", "index_basis", "year"], as_index=False
    )["index_value"].mean()
    zhvi = trend.set_index(["state_abbr", "year"])["zhvi_annual_mean_usd"]
    rows: list[dict[str, Any]] = []
    for (flavour, state, abbr, basis), group in fhfa_annual.groupby(
        ["flavour", "state", "state_abbr", "index_basis"], sort=True
    ):
        index_by_year = group.set_index("year")["index_value"]
        fhfa_21_25 = am.growth_pct(
            float(index_by_year[2021]), float(index_by_year[2025])
        )
        fhfa_15_25 = am.growth_pct(
            float(index_by_year[2015]), float(index_by_year[2025])
        )
        zhvi_21_25 = am.growth_pct(float(zhvi[(abbr, 2021)]), float(zhvi[(abbr, 2025)]))
        zhvi_15_25 = am.growth_pct(float(zhvi[(abbr, 2015)]), float(zhvi[(abbr, 2025)]))
        rows.append(
            {
                "state": state,
                "state_abbr": abbr,
                "flavour": flavour,
                "index_basis": basis,
                "fhfa_growth_2021_2025_pct": fhfa_21_25,
                "fhfa_growth_2015_2025_pct": fhfa_15_25,
                "zhvi_growth_2021_2025_pct": zhvi_21_25,
                "zhvi_growth_2015_2025_pct": zhvi_15_25,
                "gap_2021_2025_pp": fhfa_21_25 - zhvi_21_25,
            }
        )
    out = pd.DataFrame(rows)
    # Primary flavour first, then sensitivity; abbr tie-break (deterministic).
    order = {"purchase-only": 0, "all-transactions": 1}
    out["_order"] = out["flavour"].map(order)
    out = (
        out.sort_values(["_order", "state_abbr"], kind="mergesort")
        .drop(columns="_order")
        .reset_index(drop=True)
    )
    assert len(out) == 102, len(out)
    return out


def build_join_audit(
    root: Path,
    panel: pd.DataFrame,
    metro_monthly: pd.DataFrame,
    fhfa_crosscheck: pd.DataFrame,
) -> pd.DataFrame:
    """One row per join/filter step (plan §5), from extract audit headers."""
    raw = root / "data" / "raw"
    acs_meta = read_audit_header(raw / "acs_state_income_rent_2021_2025.csv")
    metro_meta = read_audit_header(raw / "metro_zhvi_zori_slim.csv")
    fhfa_meta = read_audit_header(raw / "fhfa_state_hpi_slim.csv")
    rows = [
        (
            "acs_state_rows_incl_pr",
            52 * 5,
            52 * 5,
            0,
            "52 state-prefix rows per ACS file x 5 years (incl. Puerto Rico)",
        ),
        (
            "acs_puerto_rico_dropped",
            52 * 5,
            51 * 5,
            5,
            "Puerto Rico (FIPS 72) dropped to match ZHVI 51 states",
        ),
        (
            "acs_slim_rows",
            acs_meta.get("acs_slim_rows", 255),
            len(panel),
            0,
            "ACS slim extract rows joined into the annual panel",
        ),
        (
            "state_panel_join",
            51 * 5,
            len(panel),
            51 * 5 - len(panel),
            "annual-mean ZHVI inner-join ACS income/rent, 2021-2025",
        ),
        (
            "metro_region_id_join",
            metro_meta.get("zhvi_metro_rows", 0),
            metro_meta.get("region_ids_in_both", 0),
            metro_meta.get("zhvi_only_ids", 0),
            "ZHVI metro RegionIDs also in ZORI; no fuzzy name matching",
        ),
        (
            "metro_zori_only_ids",
            metro_meta.get("zori_metro_rows", 0),
            metro_meta.get("region_ids_in_both", 0),
            metro_meta.get("zori_only_ids", 0),
            "ZORI RegionIDs with no ZHVI metro row",
        ),
        (
            "metro_top25_selection",
            metro_meta.get("region_ids_in_both", 0),
            26,
            metro_meta.get("region_ids_in_both", 0) - 26,
            "U.S. + top 25 metros by ZHVI SizeRank present in both files",
        ),
        (
            "metro_monthly_rows",
            26 * 142,
            len(metro_monthly),
            26 * 142 - len(metro_monthly),
            "26 regions x 142 months 2015-01..2026-10, no missing values",
        ),
        (
            "fhfa_state_rows",
            fhfa_meta.get("fhfa_purchase_only_state_rows", 0)
            + fhfa_meta.get("fhfa_all_transactions_state_rows", 0),
            fhfa_meta.get("fhfa_slim_rows", 0),
            fhfa_meta.get("fhfa_purchase_only_state_rows", 0)
            + fhfa_meta.get("fhfa_all_transactions_state_rows", 0)
            - fhfa_meta.get("fhfa_slim_rows", 0),
            "traditional state quarterly, both flavours, slim from 2000Q1",
        ),
        (
            "fhfa_crosscheck_rows",
            51 * 2,
            len(fhfa_crosscheck),
            51 * 2 - len(fhfa_crosscheck),
            "51 states x purchase-only (SA) + all-transactions (NSA)",
        ),
    ]
    return pd.DataFrame(
        rows, columns=["step", "rows_in", "rows_out", "rows_dropped", "note"]
    )


def build_processed(root: Path) -> dict[str, pd.DataFrame]:
    """Build all seven processed CSVs from the committed extracts."""
    extracts = read_extracts(root)
    trend_full = am.annual_means_from_wide(extracts["zhvi_state"])
    trend = trend_full[
        [
            "state",
            "state_abbr",
            "year",
            "zhvi_annual_mean_usd",
            "months_in_year",
            "is_partial_year",
            "zhvi_index_2000",
            "zhvi_index_2015",
        ]
    ]
    panel = build_panel(trend_full, extracts["acs"])
    national = build_national(trend, panel, extracts["metro"])
    metro_monthly = build_metro_monthly(extracts["metro"])
    metro_latest = build_metro_latest(metro_monthly)
    crosscheck = build_fhfa_crosscheck(extracts["fhfa"], trend)
    audit = build_join_audit(root, panel, metro_monthly, crosscheck)
    frames = {
        "state_affordability_annual.csv": panel,
        "state_zhvi_trend_annual.csv": trend,
        "national_trend_indexed.csv": national,
        "metro_price_to_rent_monthly.csv": metro_monthly,
        "metro_price_to_rent_latest.csv": metro_latest,
        "fhfa_growth_crosscheck.csv": crosscheck,
        "join_audit.csv": audit,
    }
    processed_dir = root / "data" / "processed"
    for name in PROCESSED_FILES:
        write_csv(frames[name], processed_dir / name)
    return frames


# ----------------------------------------------------------------------
# Live / offline / synthetic drivers
# ----------------------------------------------------------------------


def run_live(root: Path) -> dict[str, Any]:
    """Download, assert anchors, write extracts + data_source.json, build."""
    raw = root / "data" / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    sources: list[dict[str, Any]] = []

    def record(name: str, url: str, filename: str, payload: bytes, rows: int) -> None:
        (raw / filename).write_bytes(payload)
        sources.append(
            {
                "name": name,
                "url": url,
                "file": f"data/raw/{filename}",
                "bytes": len(payload),
                "sha256": _sha256(payload),
                "rows": rows,
            }
        )

    zhvi_state = fetch(ZHVI_STATE_URL)
    state_frame = assert_zhvi_state(zhvi_state)
    record(
        "Zillow ZHVI state",
        ZHVI_STATE_URL,
        "zhvi_state_monthly.csv",
        zhvi_state,
        len(state_frame),
    )

    zhvi_metro = fetch(ZHVI_METRO_URL)
    zori_metro = fetch(ZORI_METRO_URL)
    metro_slim, metro_meta = build_metro_slim(zhvi_metro, zori_metro)
    record(
        "Zillow ZHVI metro (full download)",
        ZHVI_METRO_URL,
        "zhvi_metro_full.csv",
        zhvi_metro,
        metro_meta["zhvi_metro_rows"],
    )
    record(
        "Zillow ZORI metro (full download)",
        ZORI_METRO_URL,
        "zori_metro_full.csv",
        zori_metro,
        metro_meta["zori_metro_rows"],
    )

    acs_payloads: dict[tuple[int, str], bytes] = {}
    for year in am.PANEL_YEARS:
        for table in ("b19013", "b25064"):
            url = ACS_URL_TEMPLATE.format(year=year, table=table)
            payload = fetch(url)
            acs_payloads[(year, table)] = payload
            record(
                f"Census ACS 1-year {year} {table.upper()}",
                url,
                f"acsdt1y{year}-{table}.dat",
                payload,
                payload.count(b"\n") - 1,
            )
    acs_slim = build_acs_slim(acs_payloads)

    fhfa_payload = fetch(FHFA_URL)
    fhfa_slim, fhfa_meta = build_fhfa_slim(fhfa_payload)
    record(
        "FHFA HPI master (full download)",
        FHFA_URL,
        "fhfa_hpi_master.csv",
        fhfa_payload,
        fhfa_payload.count(b"\n") - 1,
    )

    acs_path = raw / "acs_state_income_rent_2021_2025.csv"
    acs_path.write_text(
        _audit_header({"acs_slim_rows": len(acs_slim)})
        + acs_slim.to_csv(index=False, lineterminator="\n"),
        encoding="utf-8",
    )
    metro_path = raw / "metro_zhvi_zori_slim.csv"
    metro_path.write_text(
        _audit_header(metro_meta) + metro_slim.to_csv(index=False, lineterminator="\n"),
        encoding="utf-8",
    )
    fhfa_path = raw / "fhfa_state_hpi_slim.csv"
    fhfa_path.write_text(
        _audit_header(fhfa_meta)
        + fhfa_slim.to_csv(index=False, lineterminator="\n", float_format="%.3f"),
        encoding="utf-8",
    )
    for path in (acs_path, metro_path, fhfa_path):
        assert path.stat().st_size < 1_000_000, (path, path.stat().st_size)

    data_source: dict[str, Any] = {
        "synthetic": False,
        "download_date": date.today().isoformat(),
        "sources": sources,
        "committed_extracts": [
            "data/raw/zhvi_state_monthly.csv",
            "data/raw/acs_state_income_rent_2021_2025.csv",
            "data/raw/metro_zhvi_zori_slim.csv",
            "data/raw/fhfa_state_hpi_slim.csv",
        ],
        "deleted_after_build": [f"data/raw/{name}" for name in DOWNLOAD_FILES],
        "fhfa_index_basis": {
            "purchase-only": "SA (index_sa)",
            "all-transactions": "NSA (index_nsa; no SA published for state rows)",
        },
        "attribution": (
            "Source: Zillow Research (ZHVI/ZORI); U.S. Census Bureau ACS "
            "1-year 2021-2025; Source: FHFA House Price Index; not "
            "endorsed/certified by FHFA."
        ),
        "notes": (
            "No state-level ZORI exists; state rent is ACS median gross "
            "rent, metro rent is ZORI. Puerto Rico dropped from ACS to "
            "match ZHVI 51 states. Large downloads are git-ignored by "
            "exact path and deleted before validate."
        ),
    }
    (root / "data" / "data_source.json").write_text(
        json.dumps(data_source, indent=2) + "\n", encoding="utf-8"
    )
    build_processed(root)
    return data_source


def run_offline(root: Path) -> dict[str, pd.DataFrame]:
    """Rebuild processed CSVs from extracts; never touch data_source.json."""
    return build_processed(root)


def run_synthetic(root: Path, output_dir: Path | None = None) -> Path:
    """Labelled synthetic fallback (seed 42); refuses to clobber live data."""
    source_path = root / "data" / "data_source.json"
    if output_dir is None and source_path.exists():
        existing = json.loads(source_path.read_text(encoding="utf-8"))
        if not existing.get("synthetic", False):
            raise RuntimeError(
                "refusing to clobber live outputs with synthetic data; "
                "pass --output-dir for a labelled synthetic sample"
            )
    rng = np.random.default_rng(42)
    target = (output_dir or root / "data" / "raw") / "housing_synthetic.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "synthetic": True,
        "seed": 42,
        "note": "Labelled synthetic fallback only; never presented as findings.",
        "sample_price_to_income": [round(float(v), 6) for v in rng.normal(5, 1, 5)],
    }
    target.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return target


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--use-cache", action="store_true")
    parser.add_argument("--synthetic", action="store_true")
    parser.add_argument("--output-dir", type=Path, default=None)
    args = parser.parse_args(argv)
    root = project_root()
    if args.synthetic:
        print(f"synthetic sample: {run_synthetic(root, args.output_dir)}")
    elif args.offline or args.use_cache:
        frames = run_offline(root)
        print(f"offline rebuild: {len(frames)} processed CSVs")
    else:
        run_live(root)
        print("live build complete; delete the 13 downloads before validate")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
