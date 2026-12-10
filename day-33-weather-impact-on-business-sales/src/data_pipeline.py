"""Day 33 — Weather Impact On Business Sales: data pipeline.

Downloads NOAA NCEI nClimDiv state monthly tmax + precipitation (keyless
bulk files) and U.S. Census retail-sales series via FRED (keyless CSVs),
joins them into two geography-matched pairs — national (CONUS, area 110)
with RSXFS and California (area 004) with MSRS — and computes descriptive
associations only: Pearson r with Fisher-z 95% CIs, Spearman rho, lag /
placebo correlations, hot/cold/wet/dry flag comparisons, a California
subsector contrast, extreme-month case tables and a labelled
seasonal-naive baseline benchmark.

No causal claims are made anywhere: every number is an association
between two published series. The two pairs are NEVER pooled into one
number. The pandemic window 2020-01 – 2021-12 is flagged in both pairs
and every headline figure is reported full-window AND ex-pandemic.

CLI:
    python src/data_pipeline.py                  # live download
    python src/data_pipeline.py --offline        # rebuild from committed
                                                 # data/raw/fred_*.csv +
                                                 # data/processed/weather_monthly.csv
    python src/data_pipeline.py --synthetic      # labelled synthetic
                                                 # fallback, seed 42,
                                                 # California pair only
"""

from __future__ import annotations

import argparse
import json
import re
import time
from datetime import date
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import requests

BASE_URL: str = (
    "https://www.ncei.noaa.gov/monitoring-content/data/us/climdiv/monthly/current/"
)
FRED_URL: str = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={series}"
TIMEOUT_SECONDS: int = 60
MAX_ATTEMPTS: int = 3
NATIONAL_AREA: str = "110"
CALIFORNIA_AREA: str = "004"
ELEMENT_TMAX: str = "27"
ELEMENT_PCPN: str = "01"
ELEMENT_TMPC: str = "02"
NORMALS_PERIOD_1991_2020: str = "0010"
MISSING_TEMP: float = -99.90
MISSING_PCPN: float = -9.99
PANDEMIC_START: str = "2020-01"
PANDEMIC_END: str = "2021-12"
HOT_THRESHOLD_F: float = 2.0
COLD_THRESHOLD_F: float = -2.0
WET_THRESHOLD_IN: float = 1.0
DRY_THRESHOLD_IN: float = -1.0
LAGS: tuple[int, ...] = (-2, -1, 0, 1, 2)
SIGNAL_BAR_R: float = 0.3
FRED_SERIES: tuple[str, ...] = ("RSXFS", "MSRSCATOTAL", "MSRSCA445", "MSRSCA448")
SYNTHETIC_SEED: int = 42

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"

MONTH_COLS: list[str] = [f"m{i:02d}" for i in range(1, 13)]
YEAR_RE: re.Pattern[str] = re.compile(r"^\d{4}$")
PROCDATE_RE: re.Pattern[str] = re.compile(r"^\d{8}$")

ATTRIBUTION: dict[str, str] = {
    "weather": (
        "NOAA National Centers for Environmental Information (NCEI), " "nClimDiv v1.0.0"
    ),
    "national_sales": (
        "U.S. Census Bureau, Advance Monthly Retail Trade Survey, "
        "via FRED (Federal Reserve Bank of St. Louis), series RSXFS"
    ),
    "california_sales": (
        "U.S. Census Bureau, Monthly State Retail Sales (experimental "
        "product), via FRED, series MSRSCATOTAL / MSRSCA445 / MSRSCA448"
    ),
}
MSRS_CAVEAT: str = (
    "MSRS is an experimental blended Census product: YoY % only, "
    "not seasonally adjusted, published ~3 months after month's end."
)


def read_procdate(base_url: str = BASE_URL) -> str:
    """Read the nClimDiv vintage pointer and validate it is YYYYMMDD."""
    response = requests.get(base_url + "procdate.txt", timeout=TIMEOUT_SECONDS)
    response.raise_for_status()
    procdate = response.text.strip()
    if not PROCDATE_RE.match(procdate):
        raise ValueError(f"Unexpected procdate contents: {procdate!r}")
    return procdate


def download_file(url: str, dest: Path) -> Path:
    """Download one file with up to MAX_ATTEMPTS attempts, backoff between.

    Raises the last requests error after the final attempt.
    """
    last_error: Exception | None = None
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            response = requests.get(url, timeout=TIMEOUT_SECONDS)
            response.raise_for_status()
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(response.content)
            return dest
        except requests.RequestException as exc:
            last_error = exc
            if attempt < MAX_ATTEMPTS:
                time.sleep(2**attempt)
    assert last_error is not None
    raise last_error


def parse_nclimdiv_state(path: Path, element: str) -> pd.DataFrame:
    """Parse an nClimDiv STATE fixed-width file for one element code.

    State layout (official state-readme): state code chars 1-3, division
    digit char 4 (= 0), element code chars 5-6, year chars 7-10, then 12
    monthly values of 7 chars each starting at char 11. Rows whose
    element code differs are dropped; rows whose year is not a 4-digit
    year raise ValueError. Missing values (-99.90 temperature, -9.99
    precipitation) become NaN.

    Returns a wide frame: area, year, m01..m12.
    """
    names = ["area_div", "element_code", "year_raw"] + MONTH_COLS
    frame = pd.read_fwf(
        path,
        widths=[4, 2, 4] + [7] * 12,
        header=None,
        names=names,
        dtype=str,
    )
    frame["area"] = frame["area_div"].str[:3]
    frame["element_code"] = frame["element_code"].str.strip()
    frame["year_raw"] = frame["year_raw"].str.strip()
    kept = frame[frame["element_code"] == element].copy()
    bad_years = kept.loc[~kept["year_raw"].str.match(YEAR_RE), "year_raw"]
    if not bad_years.empty:
        raise ValueError(
            f"Non-4-digit year values in {path.name}: "
            f"{sorted(set(bad_years.tolist()))}"
        )
    kept["year"] = kept["year_raw"].astype(int)
    missing = MISSING_PCPN if element == ELEMENT_PCPN else MISSING_TEMP
    for col in MONTH_COLS:
        values = pd.to_numeric(kept[col], errors="coerce")
        kept[col] = values.where(values != missing, np.nan)
    return kept[["area", "year"] + MONTH_COLS].reset_index(drop=True)


def parse_normals(path: Path, element: str) -> pd.DataFrame:
    """Parse an nClimDiv normals file, keeping the 1991-2020 period only.

    The normals files share the state fixed-width layout, but the year
    field is a period code: 0010 means 1991-2020 (normals-readme). Only
    period-0010 rows are kept; other periods are dropped.

    Returns a wide frame: area, m01..m12 (calendar-month normals).
    """
    names = ["area_div", "element_code", "year_raw"] + MONTH_COLS
    frame = pd.read_fwf(
        path,
        widths=[4, 2, 4] + [7] * 12,
        header=None,
        names=names,
        dtype=str,
    )
    frame["area"] = frame["area_div"].str[:3]
    frame["element_code"] = frame["element_code"].str.strip()
    frame["year_raw"] = frame["year_raw"].str.strip()
    kept = frame[
        (frame["element_code"] == element)
        & (frame["year_raw"] == NORMALS_PERIOD_1991_2020)
    ].copy()
    if kept.empty:
        raise ValueError(f"No 1991-2020 (period 0010) normals rows in {path.name}")
    missing = MISSING_PCPN if element == ELEMENT_PCPN else MISSING_TEMP
    for col in MONTH_COLS:
        values = pd.to_numeric(kept[col], errors="coerce")
        kept[col] = values.where(values != missing, np.nan)
    return kept[["area"] + MONTH_COLS].reset_index(drop=True)


def to_monthly_long(frame: pd.DataFrame, value_col: str) -> pd.DataFrame:
    """Melt a wide (area, year, m01..m12) frame to (area, year_month, value)."""
    long = frame.melt(
        id_vars=["area", "year"],
        value_vars=MONTH_COLS,
        var_name="month",
        value_name=value_col,
    )
    long["month_num"] = long["month"].str[1:].astype(int)
    long["year_month"] = (
        long["year"].astype(str) + "-" + long["month_num"].astype(str).str.zfill(2)
    )
    return (
        long[["area", "year_month", value_col]]
        .sort_values(["area", "year_month"])
        .reset_index(drop=True)
    )


def compute_anomalies(monthly: pd.DataFrame, normals: pd.DataFrame) -> pd.DataFrame:
    """Add anomaly vs 1991-2020 normal and YoY-change columns.

    ``monthly`` has area, year_month, tmax, pcpn. ``normals`` has area,
    month (1-12), tmax_normal, pcpn_normal. Anomaly = monthly value minus
    the calendar-month normal. YoY change = value minus the same month a
    year earlier, per area.
    """
    frame = monthly.copy()
    frame["month_num"] = frame["year_month"].str[5:].astype(int)
    merged = frame.merge(normals, on=["area", "month_num"], how="left")
    merged["tmax_anomaly"] = merged["tmax"] - merged["tmax_normal"]
    merged["pcpn_anomaly"] = merged["pcpn"] - merged["pcpn_normal"]
    merged = merged.sort_values(["area", "year_month"]).reset_index(drop=True)
    for col in ("tmax", "pcpn"):
        merged[f"{col}_yoy"] = merged.groupby("area")[col].diff(12)
    return merged.drop(columns=["month_num"])


def fallback_normals(monthly: pd.DataFrame) -> pd.DataFrame:
    """Calendar-month mean normals over the analysis window (fallback).

    Used only if the 1991-2020 normals file is missing at build time.
    The choice is recorded in data_source.json — never silent.
    """
    frame = monthly.copy()
    frame["month_num"] = frame["year_month"].str[5:].astype(int)
    grouped = (
        frame.groupby(["area", "month_num"])[["tmax", "pcpn"]].mean().reset_index()
    )
    return grouped.rename(columns={"tmax": "tmax_normal", "pcpn": "pcpn_normal"})


def fetch_fred(series: str, dest: Path) -> pd.DataFrame:
    """Download one keyless FRED fredgraph.csv and return (date, value)."""
    download_file(FRED_URL.format(series=series), dest)
    frame = pd.read_csv(dest)
    date_col = frame.columns[0]
    value_col = frame.columns[1]
    out = pd.DataFrame(
        {
            "date": pd.to_datetime(frame[date_col]),
            "value": pd.to_numeric(frame[value_col], errors="coerce"),
        }
    )
    return out.sort_values("date").reset_index(drop=True)


def build_sales(sales_frames: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Build the long sales table: series, year_month, value, mom_pct, yoy_pct.

    RSXFS gets MoM % and YoY % computed from its SA levels; the MSRS
    series are YoY % as published (their value column IS the YoY %).
    """
    rows: list[pd.DataFrame] = []
    for series, frame in sales_frames.items():
        part = frame.copy()
        part["year_month"] = part["date"].dt.strftime("%Y-%m")
        if series == "RSXFS":
            part["mom_pct"] = part["value"].pct_change() * 100.0
            part["yoy_pct"] = part["value"].pct_change(12) * 100.0
        else:
            part["mom_pct"] = np.nan
            part["yoy_pct"] = part["value"]
        part["series"] = series
        rows.append(part[["series", "year_month", "value", "mom_pct", "yoy_pct"]])
    return pd.concat(rows, ignore_index=True).sort_values(["series", "year_month"])


def join_pair(weather: pd.DataFrame, sales: pd.DataFrame, area: str) -> pd.DataFrame:
    """Inner-join one area's weather with its sales frame on year-month.

    ``sales`` must carry year_month and a primary ``sales`` column (plus
    any extra series columns). Months missing on either side are dropped;
    the caller reports them from the weather/sales windows. Adds the
    pandemic flag (2020-01 – 2021-12) and hot/cold/wet/dry flags.
    """
    pair = weather[weather["area"] == area].copy()
    pair = pair.merge(sales, on="year_month", how="inner")
    pair = pair[pair["sales"].notna()].copy()
    pair = pair.sort_values("year_month").reset_index(drop=True)
    pair["pandemic"] = (pair["year_month"] >= PANDEMIC_START) & (
        pair["year_month"] <= PANDEMIC_END
    )
    pair["hot"] = pair["tmax_anomaly"] >= HOT_THRESHOLD_F
    pair["cold"] = pair["tmax_anomaly"] <= COLD_THRESHOLD_F
    pair["wet"] = pair["pcpn_anomaly"] >= WET_THRESHOLD_IN
    pair["dry"] = pair["pcpn_anomaly"] <= DRY_THRESHOLD_IN
    return pair


def pearson_ci(x: pd.Series, y: pd.Series) -> tuple[float, float, float, int]:
    """Pearson r with a Fisher-z 95% CI (numpy only, no scipy).

    Returns (r, ci_low, ci_high, n) on the pairwise-complete months.
    CI is NaN when n < 4.
    """
    aligned = pd.DataFrame({"x": x, "y": y}).dropna()
    n = len(aligned)
    if n < 2:
        return float("nan"), float("nan"), float("nan"), n
    r = float(
        np.corrcoef(
            aligned["x"].to_numpy(dtype=float), aligned["y"].to_numpy(dtype=float)
        )[0, 1]
    )
    if n < 4 or not np.isfinite(r):
        return r, float("nan"), float("nan"), n
    clipped = float(np.clip(r, -0.999999, 0.999999))
    z = float(np.arctanh(clipped))
    se = 1.0 / float(np.sqrt(n - 3))
    lo = float(np.tanh(z - 1.96 * se))
    hi = float(np.tanh(z + 1.96 * se))
    return r, lo, hi, n


def spearman_rho(x: pd.Series, y: pd.Series) -> float:
    """Spearman rho: Pearson r of the ranks (average ties), no scipy."""
    aligned = pd.DataFrame({"x": x, "y": y}).dropna()
    if len(aligned) < 2:
        return float("nan")
    rx = aligned["x"].rank(method="average")
    ry = aligned["y"].rank(method="average")
    r, _, _, _ = pearson_ci(rx, ry)
    return r


def lag_correlations(
    pair: pd.DataFrame,
    weather_col: str,
    sales_col: str,
    ex_pandemic: bool = False,
) -> pd.DataFrame:
    """Pearson r + CI + n + Spearman per lag in LAGS.

    Lag k shifts the weather series by -k months relative to sales:
    lag -1 = weather one month BEFORE sales (weather leads);
    lag +1 = weather one month AFTER sales (placebo — sales leading
    weather). The shift is applied on the full frame before any
    pandemic filter, so lags never bridge the pandemic gap.
    """
    rows: list[dict[str, Any]] = []
    for lag in LAGS:
        shifted = pair[weather_col].shift(-lag)
        aligned = pd.DataFrame(
            {
                "weather": shifted,
                "sales": pair[sales_col],
                "pandemic": pair["pandemic"],
            }
        ).dropna(subset=["weather", "sales"])
        if ex_pandemic:
            aligned = aligned[~aligned["pandemic"].astype(bool)]
        r, lo, hi, n = pearson_ci(aligned["weather"], aligned["sales"])
        rows.append(
            {
                "lag": lag,
                "r": r,
                "ci_low": lo,
                "ci_high": hi,
                "n": n,
                "spearman_rho": spearman_rho(aligned["weather"], aligned["sales"]),
            }
        )
    return pd.DataFrame(rows)


def flag_comparison(
    pair: pd.DataFrame, flag_col: str, sales_col: str, ex_pandemic: bool = False
) -> dict[str, float]:
    """Mean sales in flagged vs unflagged months + Welch 95% CI of the diff."""
    frame = pair if not ex_pandemic else pair[~pair["pandemic"].astype(bool)]
    flagged = frame.loc[frame[flag_col], sales_col].dropna()
    unflagged = frame.loc[~frame[flag_col], sales_col].dropna()
    n_flag = len(flagged)
    n_unflag = len(unflagged)
    if n_flag == 0 or n_unflag == 0:
        return {
            "mean_flagged": float("nan"),
            "mean_unflagged": float("nan"),
            "diff": float("nan"),
            "ci_low": float("nan"),
            "ci_high": float("nan"),
            "n_flagged": float(n_flag),
            "n_unflagged": float(n_unflag),
        }
    mean_f = float(flagged.mean())
    mean_u = float(unflagged.mean())
    diff = mean_f - mean_u
    se = float(
        np.sqrt(
            float(flagged.var(ddof=1)) / n_flag
            + float(unflagged.var(ddof=1)) / n_unflag
        )
    )
    return {
        "mean_flagged": mean_f,
        "mean_unflagged": mean_u,
        "diff": diff,
        "ci_low": diff - 1.96 * se,
        "ci_high": diff + 1.96 * se,
        "n_flagged": float(n_flag),
        "n_unflagged": float(n_unflag),
    }


def _corr_rows(
    pair: pd.DataFrame,
    pair_name: str,
    weather_vars: list[str],
    sales_col: str,
) -> list[dict[str, Any]]:
    """Correlation rows for one pair: every weather var, window and lag."""
    rows: list[dict[str, Any]] = []
    for weather_var in weather_vars:
        for ex_pandemic in (False, True):
            window = "ex_pandemic" if ex_pandemic else "full"
            lagged = lag_correlations(
                pair, weather_var, sales_col, ex_pandemic=ex_pandemic
            )
            for _, row in lagged.iterrows():
                rows.append(
                    {
                        "pair": pair_name,
                        "kind": "correlation",
                        "weather_var": weather_var,
                        "window": window,
                        "lag": int(row["lag"]),
                        "r": float(row["r"]),
                        "ci_low": float(row["ci_low"]),
                        "ci_high": float(row["ci_high"]),
                        "n": int(row["n"]),
                        "spearman_rho": float(row["spearman_rho"]),
                        "flag": "",
                        "n_flagged": np.nan,
                        "mean_flagged": np.nan,
                        "mean_unflagged": np.nan,
                        "diff": np.nan,
                        "diff_ci_low": np.nan,
                        "diff_ci_high": np.nan,
                        "verdict": "",
                    }
                )
    return rows


def _flag_rows(
    pair: pd.DataFrame, pair_name: str, sales_col: str
) -> list[dict[str, Any]]:
    """Flag-comparison rows for one pair: every flag, both windows."""
    rows: list[dict[str, Any]] = []
    for flag_col in ("hot", "cold", "wet", "dry"):
        for ex_pandemic in (False, True):
            window = "ex_pandemic" if ex_pandemic else "full"
            comp = flag_comparison(pair, flag_col, sales_col, ex_pandemic=ex_pandemic)
            rows.append(
                {
                    "pair": pair_name,
                    "kind": "flag",
                    "weather_var": "",
                    "window": window,
                    "lag": 0,
                    "r": np.nan,
                    "ci_low": np.nan,
                    "ci_high": np.nan,
                    "n": int(comp["n_flagged"] + comp["n_unflagged"]),
                    "spearman_rho": np.nan,
                    "flag": flag_col,
                    "n_flagged": comp["n_flagged"],
                    "mean_flagged": comp["mean_flagged"],
                    "mean_unflagged": comp["mean_unflagged"],
                    "diff": comp["diff"],
                    "diff_ci_low": comp["ci_low"],
                    "diff_ci_high": comp["ci_high"],
                    "verdict": "",
                }
            )
    return rows


def _decision_rows(
    national: pd.DataFrame, california: pd.DataFrame
) -> list[dict[str, Any]]:
    """One decision row per pair, judged on the ex-pandemic lag-0 bar.

    The bar is cleared only if |r| >= 0.3 AND the 95% CI excludes 0 for
    the same-month correlation, on the ex-pandemic window. A pair that
    clears the bar on either weather variable is a signal; otherwise
    the verdict is the plain null-result wording.
    """
    rows: list[dict[str, Any]] = []
    specs = [
        ("national", national, ["tmax_anomaly", "pcpn_anomaly"], "sales"),
        ("california", california, ["tmax_yoy", "pcpn_yoy"], "sales"),
    ]
    for pair_name, pair, weather_vars, sales_col in specs:
        cleared: list[str] = []
        for weather_var in weather_vars:
            lagged = lag_correlations(pair, weather_var, sales_col, ex_pandemic=True)
            row = lagged[lagged["lag"] == 0].iloc[0]
            r = float(row["r"])
            lo = float(row["ci_low"])
            hi = float(row["ci_high"])
            if (
                abs(r) >= SIGNAL_BAR_R
                and np.isfinite(lo)
                and np.isfinite(hi)
                and (hi < 0 or lo > 0)
            ):
                cleared.append(weather_var)
        if cleared:
            verdict = "signal strong enough to plan on (" + ", ".join(cleared) + ")"
        else:
            verdict = "no weather signal strong enough to plan on"
        rows.append(
            {
                "pair": pair_name,
                "kind": "decision",
                "weather_var": ";".join(cleared),
                "window": "ex_pandemic",
                "lag": 0,
                "r": np.nan,
                "ci_low": np.nan,
                "ci_high": np.nan,
                "n": len(pair[~pair["pandemic"].astype(bool)]),
                "spearman_rho": np.nan,
                "flag": "",
                "n_flagged": np.nan,
                "mean_flagged": np.nan,
                "mean_unflagged": np.nan,
                "diff": np.nan,
                "diff_ci_low": np.nan,
                "diff_ci_high": np.nan,
                "verdict": verdict,
            }
        )
    return rows


def build_association_summary(
    national: pd.DataFrame, california: pd.DataFrame
) -> pd.DataFrame:
    """Master results table: correlations, flag rows, decision rows.

    The two pairs are never combined: every row carries a ``pair`` of
    ``national`` or ``california`` and no pooled row is emitted.
    """
    rows: list[dict[str, Any]] = []
    rows += _corr_rows(
        national,
        "national",
        ["tmax_anomaly", "pcpn_anomaly", "tmax_yoy", "pcpn_yoy"],
        "sales",
    )
    rows += _corr_rows(
        california,
        "california",
        ["tmax_yoy", "pcpn_yoy", "tmax_anomaly", "pcpn_anomaly"],
        "sales",
    )
    rows += _flag_rows(national, "national", "sales")
    rows += _flag_rows(california, "california", "sales")
    rows += _decision_rows(national, california)
    summary = pd.DataFrame(rows)
    for col in ("r", "ci_low", "ci_high", "spearman_rho"):
        summary[col] = summary[col].round(3)
    for col in (
        "mean_flagged",
        "mean_unflagged",
        "diff",
        "diff_ci_low",
        "diff_ci_high",
    ):
        summary[col] = summary[col].round(2)
    return summary


def build_extreme_months(
    national: pd.DataFrame, california: pd.DataFrame
) -> pd.DataFrame:
    """10 hottest / 10 coldest / 10 wettest months per pair, with sales."""
    rows: list[dict[str, Any]] = []
    for pair_name, pair in (("national", national), ("california", california)):
        for rank_type, col, ascending in (
            ("hottest", "tmax_anomaly", False),
            ("coldest", "tmax_anomaly", True),
            ("wettest", "pcpn_anomaly", False),
        ):
            # Deterministic tie-break (Day 33 CI #439): exact ties exist
            # on the 2-decimal sort key — California coldest has two
            # months at -3.4 F straddling the rank-10 cut (2023-01 in,
            # 2024-03 out), and the national wettest top 10 holds three
            # months at 1.01 in — so the top 10 must not depend on the
            # sort implementation or the input row order. Earliest month
            # wins ties; the committed CSV is unchanged by this (its
            # tied months are already earliest-first).
            top = pair.sort_values(
                [col, "year_month"], ascending=[ascending, True]
            ).head(10)
            for rank, (_, row) in enumerate(top.iterrows(), start=1):
                rows.append(
                    {
                        "pair": pair_name,
                        "rank_type": rank_type,
                        "rank": rank,
                        "year_month": row["year_month"],
                        "tmax_anomaly": round(float(row["tmax_anomaly"]), 1),
                        "pcpn_anomaly": round(float(row["pcpn_anomaly"]), 2),
                        "sales": round(float(row["sales"]), 2),
                    }
                )
    return pd.DataFrame(rows)


def build_subsector(sales: pd.DataFrame, weather: pd.DataFrame) -> pd.DataFrame:
    """California subsector contrast: total vs 445 vs 448 correlations.

    Same-month r + 95% CI + n for each series against the YoY change in
    tmax and pcpn, full + ex-pandemic windows.
    """
    ca_weather = weather[weather["area"] == CALIFORNIA_AREA].copy()
    wide = sales.pivot(index="year_month", columns="series", values="yoy_pct")
    frame = ca_weather.merge(wide, left_on="year_month", right_index=True, how="inner")
    frame["pandemic"] = (frame["year_month"] >= PANDEMIC_START) & (
        frame["year_month"] <= PANDEMIC_END
    )
    rows: list[dict[str, Any]] = []
    series_names = {
        "MSRSCATOTAL": "total",
        "MSRSCA445": "food_beverage_445",
        "MSRSCA448": "clothing_448",
    }
    for series, label in series_names.items():
        for weather_var in ("tmax_yoy", "pcpn_yoy"):
            for ex_pandemic in (False, True):
                window = "ex_pandemic" if ex_pandemic else "full"
                sub = (
                    frame if not ex_pandemic else frame[~frame["pandemic"].astype(bool)]
                )
                r, lo, hi, n = pearson_ci(sub[weather_var], sub[series])
                rows.append(
                    {
                        "series": label,
                        "weather_var": weather_var,
                        "window": window,
                        "r": round(r, 3),
                        "ci_low": round(lo, 3),
                        "ci_high": round(hi, 3),
                        "n": n,
                        "spearman_rho": round(
                            spearman_rho(sub[weather_var], sub[series]), 3
                        ),
                    }
                )
    return pd.DataFrame(rows)


def seasonal_naive_baseline(
    pair: pd.DataFrame, sales_col: str, zero_forecast: bool = False
) -> dict[str, float]:
    """Seasonal-naive benchmark MAE/RMSE — a labelled benchmark, not a model.

    Naive forecast = the same month last year (for YoY % measures the
    forecast is 0% change, i.e. ``zero_forecast=True``). A no-change
    reference (forecast = 0) is reported alongside. Pandemic months are
    excluded from the error average.
    """
    frame = pair.sort_values("year_month").reset_index(drop=True).copy()
    if zero_forecast:
        frame["naive_forecast"] = 0.0
    else:
        frame["naive_forecast"] = frame[sales_col].shift(12)
    frame["nochange_forecast"] = 0.0
    scored = frame[~frame["pandemic"].astype(bool)].copy()
    scored = scored[scored["naive_forecast"].notna()]
    actual = scored[sales_col].to_numpy(dtype=float)
    naive_err = actual - scored["naive_forecast"].to_numpy(dtype=float)
    nochange_err = actual - scored["nochange_forecast"].to_numpy(dtype=float)
    return {
        "mae_naive": round(float(np.mean(np.abs(naive_err))), 3),
        "rmse_naive": round(float(np.sqrt(np.mean(naive_err**2))), 3),
        "mae_nochange": round(float(np.mean(np.abs(nochange_err))), 3),
        "rmse_nochange": round(float(np.sqrt(np.mean(nochange_err**2))), 3),
        "n": float(len(scored)),
    }


def generate_synthetic(seed: int = SYNTHETIC_SEED) -> pd.DataFrame:
    """Labelled synthetic fallback: California pair only, 2019-01 – 2026-08.

    tmax anomaly ~ N(0, 2.5 F), pcpn anomaly ~ N(0, 1.0 in), sales YoY %
    = 2.0 + 0.8 * tmax anomaly + N(0, 2.0), clipped to -15..+15%.
    Subsectors use the same form with weaker (445) and stronger (448)
    tmax slopes. Never presented as real data.
    """
    rng = np.random.default_rng(seed)
    months = pd.period_range("2019-01", "2026-08", freq="M")
    year_month = [str(m) for m in months]
    tmax_anom = rng.normal(0.0, 2.5, len(months))
    pcpn_anom = rng.normal(0.0, 1.0, len(months))

    def _sales(slope: float) -> np.ndarray:
        values = 2.0 + slope * tmax_anom + rng.normal(0.0, 2.0, len(months))
        return np.clip(values, -15.0, 15.0)

    frame = pd.DataFrame(
        {
            "year_month": year_month,
            "tmax_anomaly": np.round(tmax_anom, 2),
            "pcpn_anomaly": np.round(pcpn_anom, 2),
            "tmax_yoy": np.round(tmax_anom, 2),
            "pcpn_yoy": np.round(pcpn_anom, 2),
            "sales": np.round(_sales(0.8), 2),
            "msrsca445_yoy": np.round(_sales(0.5), 2),
            "msrsca448_yoy": np.round(_sales(1.2), 2),
        }
    )
    frame["pandemic"] = (frame["year_month"] >= PANDEMIC_START) & (
        frame["year_month"] <= PANDEMIC_END
    )
    frame["hot"] = frame["tmax_anomaly"] >= HOT_THRESHOLD_F
    frame["cold"] = frame["tmax_anomaly"] <= COLD_THRESHOLD_F
    frame["wet"] = frame["pcpn_anomaly"] >= WET_THRESHOLD_IN
    frame["dry"] = frame["pcpn_anomaly"] <= DRY_THRESHOLD_IN
    return frame


def write_data_source(path: Path, record: dict[str, Any]) -> None:
    """Write the fetch record as indented JSON."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record, indent=2), encoding="utf-8")


def _round_pair_frame(frame: pd.DataFrame) -> pd.DataFrame:
    """Round a joined pair frame to the committed precision (2 dp).

    Associations are computed from the ROUNDED frame so the offline
    rebuild — which reads the committed CSV — reproduces the same
    association outputs byte-identically.
    """
    out = frame.copy()
    for col in (
        "tmax",
        "pcpn",
        "tmax_anomaly",
        "pcpn_anomaly",
        "tmax_yoy",
        "pcpn_yoy",
        "sales",
        "sales_mom_pct",
        "sales_yoy_pct",
        "sales_level",
        "msrsca445_yoy",
        "msrsca448_yoy",
    ):
        if col in out.columns:
            out[col] = out[col].round(2)
    return out


def _write_pair_csv(frame: pd.DataFrame, path: Path) -> None:
    """Write a joined pair CSV with a fixed column order."""
    cols = [
        "year_month",
        "tmax",
        "pcpn",
        "tmax_anomaly",
        "pcpn_anomaly",
        "tmax_yoy",
        "pcpn_yoy",
        "sales",
        "sales_level",
        "sales_mom_pct",
        "sales_yoy_pct",
        "msrsca445_yoy",
        "msrsca448_yoy",
        "pandemic",
        "hot",
        "cold",
        "wet",
        "dry",
    ]
    present = [c for c in cols if c in frame.columns]
    frame[present].to_csv(path, index=False)


def _build_pairs(
    weather: pd.DataFrame, sales_long: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame, list[str], list[str]]:
    """Join both pairs from the weather + sales tables.

    Returns (national, california, dropped_national, dropped_california).
    """
    sales_wide = sales_long.pivot(
        index="year_month", columns="series", values="yoy_pct"
    )
    rsxfs = sales_long[sales_long["series"] == "RSXFS"][
        ["year_month", "value", "mom_pct", "yoy_pct"]
    ].rename(
        columns={
            "value": "sales_level",
            "mom_pct": "sales_mom_pct",
            "yoy_pct": "sales_yoy_pct",
        }
    )
    national_sales = rsxfs.assign(sales=rsxfs["sales_mom_pct"])
    national = join_pair(weather, national_sales, NATIONAL_AREA)

    # California sales cover 2019-01 – 2026-08 only: restrict the pivot
    # to months with an MSRSCATOTAL value, or the dropped-month window
    # would wrongly span the RSXFS range (1992-01 – 2026-10).
    ca_wide = sales_wide.dropna(subset=["MSRSCATOTAL"])
    ca_sales = pd.DataFrame(
        {
            "year_month": ca_wide.index,
            "sales": ca_wide["MSRSCATOTAL"],
            "sales_yoy_pct": ca_wide["MSRSCATOTAL"],
            "msrsca445_yoy": ca_wide["MSRSCA445"],
            "msrsca448_yoy": ca_wide["MSRSCA448"],
        }
    ).reset_index(drop=True)
    california = join_pair(weather, ca_sales, CALIFORNIA_AREA)

    def _dropped(area: str, joined: pd.DataFrame, lo: str, hi: str) -> list[str]:
        window = weather[weather["area"] == area]
        in_window = window[(window["year_month"] >= lo) & (window["year_month"] <= hi)]
        return sorted(set(in_window["year_month"]) - set(joined["year_month"]))

    return (
        national,
        california,
        _dropped(
            NATIONAL_AREA,
            national,
            str(national_sales["year_month"].min()),
            str(national_sales["year_month"].max()),
        ),
        _dropped(
            CALIFORNIA_AREA,
            california,
            str(ca_sales["year_month"].min()),
            str(ca_sales["year_month"].max()),
        ),
    )


def _write_all_outputs(
    weather: pd.DataFrame,
    sales_long: pd.DataFrame,
    national: pd.DataFrame,
    california: pd.DataFrame,
) -> dict[str, int]:
    """Write every processed CSV; returns row counts per file."""
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    weather.to_csv(PROCESSED_DIR / "weather_monthly.csv", index=False)
    sales_long.to_csv(PROCESSED_DIR / "sales_monthly.csv", index=False)
    _write_pair_csv(national, PROCESSED_DIR / "national_pair.csv")
    _write_pair_csv(california, PROCESSED_DIR / "california_pair.csv")
    summary = build_association_summary(national, california)
    summary.to_csv(PROCESSED_DIR / "association_summary.csv", index=False)
    extreme = build_extreme_months(national, california)
    extreme.to_csv(PROCESSED_DIR / "extreme_months.csv", index=False)
    subsector = build_subsector(sales_long, weather)
    subsector.to_csv(PROCESSED_DIR / "subsector_correlations.csv", index=False)
    baseline_rows = [
        {
            "pair": "national",
            "sales_measure": "RSXFS MoM %",
            "label": "naive benchmark, not a model",
            **seasonal_naive_baseline(national, "sales"),
        },
        {
            "pair": "california",
            "sales_measure": "MSRSCATOTAL YoY %",
            "label": "naive benchmark, not a model",
            **seasonal_naive_baseline(california, "sales", zero_forecast=True),
        },
    ]
    pd.DataFrame(baseline_rows).to_csv(
        PROCESSED_DIR / "baseline_benchmark.csv", index=False
    )
    return {
        "weather_monthly": len(weather),
        "sales_monthly": len(sales_long),
        "national_pair": len(national),
        "california_pair": len(california),
        "association_summary": len(summary),
        "extreme_months": len(extreme),
        "subsector_correlations": len(subsector),
        "baseline_benchmark": len(baseline_rows),
    }


def _run_live() -> int:
    """Live fetch: NOAA + FRED, then build and write all outputs."""
    started = time.monotonic()
    procdate = read_procdate()
    raw_sizes: dict[str, int] = {}
    rows_parsed: dict[str, int] = {}
    tmax_wide: pd.DataFrame | None = None
    pcpn_wide: pd.DataFrame | None = None
    tmpc_rows = 0
    for name, element in (
        ("tmax", ELEMENT_TMAX),
        ("pcpn", ELEMENT_PCPN),
        ("tmpc", ELEMENT_TMPC),
    ):
        fname = f"climdiv-{name}st-v1.0.0-{procdate}"
        dest = RAW_DIR / fname
        download_file(BASE_URL + fname, dest)
        raw_sizes[fname] = dest.stat().st_size
        parsed = parse_nclimdiv_state(dest, element)
        rows_parsed[f"rows_parsed_{name}"] = len(parsed)
        if name == "tmax":
            tmax_wide = parsed
        elif name == "pcpn":
            pcpn_wide = parsed
        else:
            tmpc_rows = len(parsed)
    assert tmax_wide is not None and pcpn_wide is not None

    normals_reference = "1991–2020"
    normals_tmax: pd.DataFrame | None = None
    normals_pcpn: pd.DataFrame | None = None
    for name, element in (("tmax", ELEMENT_TMAX), ("pcpn", ELEMENT_PCPN)):
        fname = f"climdiv-norm-{name}st-v1.0.0-{procdate}"
        dest = RAW_DIR / fname
        try:
            download_file(BASE_URL + fname, dest)
            raw_sizes[fname] = dest.stat().st_size
            parsed = parse_normals(dest, element)
        except (requests.RequestException, ValueError):
            parsed = None
        if name == "tmax":
            normals_tmax = parsed
        else:
            normals_pcpn = parsed
    if normals_tmax is None or normals_pcpn is None:
        normals_reference = (
            "analysis-window calendar-month mean (1991–2020 normals "
            "file unavailable at build time)"
        )

    tmax_long = to_monthly_long(tmax_wide, "tmax")
    pcpn_long = to_monthly_long(pcpn_wide, "pcpn")
    weather = tmax_long.merge(pcpn_long, on=["area", "year_month"])
    weather = weather[
        weather["area"].isin([NATIONAL_AREA, CALIFORNIA_AREA])
    ].reset_index(drop=True)
    if normals_tmax is not None and normals_pcpn is not None:
        norm_tmax_long = normals_tmax.melt(
            id_vars=["area"],
            value_vars=MONTH_COLS,
            var_name="month",
            value_name="tmax_normal",
        )
        norm_pcpn_long = normals_pcpn.melt(
            id_vars=["area"],
            value_vars=MONTH_COLS,
            var_name="month",
            value_name="pcpn_normal",
        )
        for frame in (norm_tmax_long, norm_pcpn_long):
            frame["month_num"] = frame["month"].str[1:].astype(int)
        normals = norm_tmax_long[["area", "month_num", "tmax_normal"]].merge(
            norm_pcpn_long[["area", "month_num", "pcpn_normal"]],
            on=["area", "month_num"],
        )
    else:
        normals = fallback_normals(weather)
    weather = compute_anomalies(weather, normals)
    weather = weather[
        [
            "area",
            "year_month",
            "tmax",
            "pcpn",
            "tmax_anomaly",
            "pcpn_anomaly",
            "tmax_yoy",
            "pcpn_yoy",
        ]
    ].round(2)
    weather = weather.sort_values(["area", "year_month"]).reset_index(drop=True)

    sales_frames: dict[str, pd.DataFrame] = {}
    rows_fetched_fred: dict[str, int] = {}
    for series in FRED_SERIES:
        dest = RAW_DIR / f"fred_{series.lower()}.csv"
        frame = fetch_fred(series, dest)
        sales_frames[series] = frame
        rows_fetched_fred[series] = len(frame)
    sales_long = build_sales(sales_frames).round(2)

    national, california, dropped_nat, dropped_ca = _build_pairs(weather, sales_long)
    national = _round_pair_frame(national)
    california = _round_pair_frame(california)
    counts = _write_all_outputs(weather, sales_long, national, california)

    record: dict[str, Any] = {
        "source": "NOAA nClimDiv + U.S. Census via FRED (RSXFS, MSRS)",
        "procdate": procdate,
        "tmax_url": BASE_URL + f"climdiv-tmaxst-v1.0.0-{procdate}",
        "pcpn_url": BASE_URL + f"climdiv-pcpnst-v1.0.0-{procdate}",
        "tmpc_url": BASE_URL + f"climdiv-tmpcst-v1.0.0-{procdate}",
        "normals_tmax_url": BASE_URL + f"climdiv-norm-tmaxst-v1.0.0-{procdate}",
        "normals_pcpn_url": BASE_URL + f"climdiv-norm-pcpnst-v1.0.0-{procdate}",
        "fred_series": {
            series: FRED_URL.format(series=series) for series in FRED_SERIES
        },
        "access_date": date.today().isoformat(),
        "window_national": "1992-01 – 2026-10",
        "window_california": "2019-01 – 2026-08",
        "normals_reference": normals_reference,
        "rows_parsed_tmax": rows_parsed["rows_parsed_tmax"],
        "rows_parsed_pcpn": rows_parsed["rows_parsed_pcpn"],
        "rows_parsed_tmpc": tmpc_rows,
        "rows_fetched_fred": rows_fetched_fred,
        "months_joined_national": len(national),
        "months_joined_california": len(california),
        "months_dropped": {
            "national": dropped_nat,
            "california": dropped_ca,
        },
        "pandemic_window": "2020-01 – 2021-12",
        "raw_file_sizes_bytes": raw_sizes,
        "raw_data_decision": (
            "The five nClimDiv state files (~1.25 MB each) are a "
            "git-ignored local build cache (data/raw/climdiv-*), "
            "re-downloaded at build time. The extracted national + "
            "California weather subset is committed as "
            "data/processed/weather_monthly.csv and the four small FRED "
            "CSVs are committed under data/raw/. Total committed data "
            "< 1 MB."
        ),
        "synthetic": False,
        "seed": None,
        "fallback_route": "live",
        "attribution": ATTRIBUTION,
        "processed_row_counts": counts,
        "fetch": {
            "mode": "live",
            "requests": 5 + len(FRED_SERIES),
            "retries": 0,
            "duration_seconds": round(time.monotonic() - started, 1),
        },
    }
    write_data_source(ROOT / "data" / "data_source.json", record)
    print(
        f"Live build complete: national n={len(national)}, "
        f"california n={len(california)}, procdate={procdate}"
    )
    return 0


def _run_offline() -> int:
    """Rebuild all processed files from committed data, with no network.

    Reads data/raw/fred_*.csv + data/processed/weather_monthly.csv and
    recomputes the joins and associations. Does NOT touch
    data_source.json (it records the fetch; a rebuild is not a fetch).
    """
    weather = pd.read_csv(PROCESSED_DIR / "weather_monthly.csv", dtype={"area": str})
    # pandas 3 reads the zero-padded area code "004" as 4; restore it.
    weather["area"] = weather["area"].str.zfill(3)
    sales_frames: dict[str, pd.DataFrame] = {}
    for series in FRED_SERIES:
        frame = pd.read_csv(RAW_DIR / f"fred_{series.lower()}.csv")
        date_col = frame.columns[0]
        value_col = frame.columns[1]
        sales_frames[series] = (
            pd.DataFrame(
                {
                    "date": pd.to_datetime(frame[date_col]),
                    "value": pd.to_numeric(frame[value_col], errors="coerce"),
                }
            )
            .sort_values("date")
            .reset_index(drop=True)
        )
    sales_long = build_sales(sales_frames).round(2)
    national, california, _, _ = _build_pairs(weather, sales_long)
    national = _round_pair_frame(national)
    california = _round_pair_frame(california)
    counts = _write_all_outputs(weather, sales_long, national, california)
    print(f"Offline rebuild complete: {counts}")
    return 0


def _run_synthetic() -> int:
    """Labelled synthetic fallback: California pair only (seed 42)."""
    started = time.monotonic()
    california = generate_synthetic()
    synthetic_record = {
        "year_month": california["year_month"],
        "tmax_anomaly": california["tmax_anomaly"],
        "pcpn_anomaly": california["pcpn_anomaly"],
        "sales_yoy_pct": california["sales"],
    }
    (RAW_DIR / "california_synthetic.json").write_text(
        json.dumps(
            pd.DataFrame(synthetic_record).to_dict(orient="records"),
            indent=2,
        ),
        encoding="utf-8",
    )
    empty = pd.DataFrame(
        columns=[
            "year_month",
            "tmax",
            "pcpn",
            "tmax_anomaly",
            "pcpn_anomaly",
            "tmax_yoy",
            "pcpn_yoy",
            "sales",
            "sales_level",
            "sales_mom_pct",
            "sales_yoy_pct",
            "msrsca445_yoy",
            "msrsca448_yoy",
            "pandemic",
            "hot",
            "cold",
            "wet",
            "dry",
        ]
    )
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    _write_pair_csv(california, PROCESSED_DIR / "california_pair.csv")
    _write_pair_csv(empty, PROCESSED_DIR / "national_pair.csv")
    # Synthetic weather + sales tables, so the processed tree stays
    # complete; data_source.json flags the whole build synthetic.
    weather_synth = pd.DataFrame(
        {
            "area": CALIFORNIA_AREA,
            "year_month": california["year_month"],
            "tmax": np.nan,
            "pcpn": np.nan,
            "tmax_anomaly": california["tmax_anomaly"],
            "pcpn_anomaly": california["pcpn_anomaly"],
            "tmax_yoy": california["tmax_yoy"],
            "pcpn_yoy": california["pcpn_yoy"],
        }
    )
    weather_synth.to_csv(PROCESSED_DIR / "weather_monthly.csv", index=False)
    sales_synth = pd.DataFrame(
        {
            "series": ["MSRSCATOTAL"] * len(california)
            + ["MSRSCA445"] * len(california)
            + ["MSRSCA448"] * len(california),
            "year_month": list(california["year_month"]) * 3,
            "value": list(california["sales"])
            + list(california["msrsca445_yoy"])
            + list(california["msrsca448_yoy"]),
            "mom_pct": np.nan,
            "yoy_pct": list(california["sales"])
            + list(california["msrsca445_yoy"])
            + list(california["msrsca448_yoy"]),
        }
    )
    sales_synth.to_csv(PROCESSED_DIR / "sales_monthly.csv", index=False)
    summary = build_association_summary(empty, california)
    summary.to_csv(PROCESSED_DIR / "association_summary.csv", index=False)
    extreme = build_extreme_months(empty, california)
    extreme.to_csv(PROCESSED_DIR / "extreme_months.csv", index=False)
    subsector = build_subsector(sales_synth, weather_synth)
    subsector.to_csv(PROCESSED_DIR / "subsector_correlations.csv", index=False)
    baseline_rows = [
        {
            "pair": "california",
            "sales_measure": "MSRSCATOTAL YoY % (synthetic)",
            "label": "naive benchmark, not a model",
            **seasonal_naive_baseline(california, "sales", zero_forecast=True),
        }
    ]
    pd.DataFrame(baseline_rows).to_csv(
        PROCESSED_DIR / "baseline_benchmark.csv", index=False
    )
    record: dict[str, Any] = {
        "source": "NOAA nClimDiv + U.S. Census via FRED (RSXFS, MSRS)",
        "procdate": None,
        "access_date": date.today().isoformat(),
        "window_national": "not available in synthetic mode",
        "window_california": "2019-01 – 2026-08",
        "normals_reference": "not applicable (synthetic)",
        "months_joined_national": 0,
        "months_joined_california": len(california),
        "months_dropped": {"national": [], "california": []},
        "pandemic_window": "2020-01 – 2021-12",
        "synthetic": True,
        "seed": SYNTHETIC_SEED,
        "fallback_route": "synthetic",
        "attribution": ATTRIBUTION,
        "fetch": {
            "mode": "synthetic",
            "requests": 0,
            "retries": 0,
            "duration_seconds": round(time.monotonic() - started, 1),
        },
    }
    write_data_source(ROOT / "data" / "data_source.json", record)
    print(
        "Synthetic build complete: California pair only, n="
        f"{len(california)}; national pair absent by design."
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    """CLI entry point: live (default), --offline, or --synthetic."""
    parser = argparse.ArgumentParser(
        description="Day 33 weather-sales impact pipeline."
    )
    parser.add_argument(
        "--offline",
        "--use-cache",
        dest="offline",
        action="store_true",
        help="Rebuild from committed data/raw + data/processed, no network.",
    )
    parser.add_argument(
        "--synthetic",
        action="store_true",
        help="Force the labelled synthetic fallback (California only).",
    )
    args = parser.parse_args(argv)
    if args.synthetic:
        return _run_synthetic()
    if args.offline:
        return _run_offline()
    return _run_live()


if __name__ == "__main__":
    raise SystemExit(main())
