"""Day 21 — data pipeline: SEC EDGAR 10-K facts + FRED macro context.

Fetches the 6 verbatim companyfacts JSONs and 2 FRED CSVs (``--live``),
or replays them from the committed cache (``--offline`` / ``--use-cache``),
then builds the FY2019–FY2026 annual panel, all ratios, the Altman Z'
classification and the SQLite database. Writes exactly the 8 frozen
processed files listed in ``plan.md`` §4, plus ``data_source.json``.

Tag map, fallbacks and per-company gaps are frozen in
``research_brief.md`` §1c — this module implements them, it does not
re-search them. A missing XBRL tag yields an empty cell (n/a), never a
zero-filled ratio.
"""

from __future__ import annotations

import argparse
import json
import sqlite3
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import requests

from src.analysis import (
    altman_zprime,
    cagr,
    current_ratio,
    debt_to_equity,
    free_cash_flow,
    gross_margin,
    health_label,
    interest_coverage,
    net_margin,
    ocf_margin,
    operating_margin,
    quick_ratio,
    revenue_growth,
    roa,
    roe,
    total_leverage,
    zprime_band,
)

USER_AGENT = "Muse-Research thulluruvinodkumar@gmail.com"
FY_MIN = 2019
FY_MAX = 2026

COMPANIES: list[dict[str, str]] = [
    {
        "ticker": "AAPL",
        "name": "Apple Inc.",
        "cik": "0000320193",
        "fy_ends": "September",
    },
    {
        "ticker": "MSFT",
        "name": "Microsoft Corp",
        "cik": "0000789019",
        "fy_ends": "June",
    },
    {
        "ticker": "NVDA",
        "name": "NVIDIA Corp",
        "cik": "0001045810",
        "fy_ends": "January",
    },
    {
        "ticker": "AMZN",
        "name": "Amazon.com, Inc.",
        "cik": "0001018724",
        "fy_ends": "December",
    },
    {
        "ticker": "WMT",
        "name": "Walmart Inc.",
        "cik": "0000104169",
        "fy_ends": "January",
    },
    {
        "ticker": "JNJ",
        "name": "Johnson & Johnson",
        "cik": "0000200406",
        "fy_ends": "December",
    },
]

# us-gaap tags (brief §1c). Revenue and liabilities have fallbacks.
TAG_REVENUE = "RevenueFromContractWithCustomerExcludingAssessedTax"
TAG_REVENUE_FALLBACK = "Revenues"
TAG_NET_INCOME = "NetIncomeLoss"
TAG_GROSS_PROFIT = "GrossProfit"
TAG_OPERATING_INCOME = "OperatingIncomeLoss"
TAG_ASSETS = "Assets"
TAG_CURRENT_ASSETS = "AssetsCurrent"
TAG_CURRENT_LIABILITIES = "LiabilitiesCurrent"
TAG_LIABILITIES = "Liabilities"
TAG_EQUITY = "StockholdersEquity"
# Long-term debt uses the NONCURRENT portion for every company: the
# `LongTermDebt` tag is total long-term debt for some filers but is only
# present for AAPL from FY2023, while `LongTermDebtNoncurrent` covers
# FY2019+ for all six (NVDA from FY2021 — its FY2019–2020 D/E is n/a).
# Mixing the two tags would change the definition mid-series (AAPL
# FY2023: LongTermDebt $105.1B vs Noncurrent $95.3B — the gap is the
# current portion). Labelled "long-term debt (noncurrent)" everywhere.
TAG_LONG_TERM_DEBT = "LongTermDebtNoncurrent"
TAG_CASH = "CashAndCashEquivalentsAtCarryingValue"
TAG_OCF = "NetCashProvidedByUsedInOperatingActivities"
# CapEx: the PP&E tag first; Amazon/NVIDIA tag purchases of property
# and equipment as ProductiveAssets in recent years.
TAG_CAPEX = "PaymentsToAcquirePropertyPlantAndEquipment"
TAG_CAPEX_FALLBACK = "PaymentsToAcquireProductiveAssets"
# Gross-profit fallbacks (AMZN/WMT do not tag GrossProfit): revenue
# minus the cost-of-sales tag each filer uses. Flagged as derived.
TAG_COST_OF_GOODS = "CostOfGoodsAndServicesSold"
TAG_COST_OF_REVENUE = "CostOfRevenue"
# Equity fallback: J&J tags no plain StockholdersEquity — it reports
# total equity including noncontrolling interest; last resort is the
# Assets − Liabilities identity (flagged as derived).
TAG_EQUITY_FALLBACK = (
    "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"
)
TAG_INTEREST = "InterestExpense"
TAG_INVENTORY = "InventoryNet"
TAG_RECEIVABLES = "AccountsReceivableNetCurrent"
TAG_PPE = "PropertyPlantAndEquipmentNet"
TAG_RETAINED_EARNINGS = "RetainedEarningsAccumulatedDeficit"

FRED_SERIES = ["DGS10", "BAA"]
FRED_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={series}"
EDGAR_FACTS_URL = "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json"


def project_root() -> Path:
    """Day folder root (parent of ``src/``)."""
    return Path(__file__).resolve().parent.parent


def _get_json(url: str) -> dict[str, Any]:
    """GET a JSON URL with the EDGAR User-Agent; one retry after 30 s on 5xx."""
    headers = {"User-Agent": USER_AGENT}
    for attempt in (1, 2):
        response = requests.get(url, headers=headers, timeout=60)
        if response.status_code == 200:
            return dict(response.json())
        if response.status_code >= 500 and attempt == 1:
            time.sleep(30)
            continue
        raise RuntimeError(f"GET {url} returned HTTP {response.status_code}")
    raise RuntimeError(f"GET {url} failed after retry")


def _get_text(url: str) -> str:
    """GET a text URL (FRED CSV); one retry after 30 s on 5xx."""
    for attempt in (1, 2):
        response = requests.get(url, timeout=60)
        if response.status_code == 200:
            return str(response.text)
        if response.status_code >= 500 and attempt == 1:
            time.sleep(30)
            continue
        raise RuntimeError(f"GET {url} returned HTTP {response.status_code}")
    raise RuntimeError(f"GET {url} failed after retry")


def select_annual(
    facts: dict[str, Any], tag: str, fy_min: int = FY_MIN, fy_max: int = FY_MAX
) -> dict[int, tuple[float, str]]:
    """Pick the fiscal-year-end 10-K value per fiscal year for one tag.

    Among 10-K facts for the tag and fiscal year, take the fact with the
    latest ``end`` date; ties break on the latest ``filed`` date.
    Returns ``{fiscal_year: (value, fy_end_date)}``.
    """
    gaap = facts.get("facts", {}).get("us-gaap", {})
    if tag not in gaap:
        return {}
    units = gaap[tag].get("units", {})
    entries: list[dict[str, Any]] = []
    for unit_entries in units.values():
        entries.extend(unit_entries)
    best: dict[int, dict[str, Any]] = {}
    for entry in entries:
        if entry.get("form") != "10-K":
            continue
        fp = entry.get("fp")
        if fp is not None and fp != "FY":
            continue
        fy_raw = entry.get("fy")
        if fy_raw is None:
            continue
        try:
            fy = int(fy_raw)
        except (TypeError, ValueError):
            continue
        if fy < fy_min or fy > fy_max:
            continue
        key = (str(entry.get("end", "")), str(entry.get("filed", "")))
        if fy not in best or key > (
            str(best[fy].get("end", "")),
            str(best[fy].get("filed", "")),
        ):
            best[fy] = entry
    out: dict[int, tuple[float, str]] = {}
    for fy, entry in best.items():
        try:
            value = float(entry["val"])
        except (KeyError, TypeError, ValueError):
            continue
        out[fy] = (value, str(entry.get("end", "")))
    return out


def _value(series: dict[int, tuple[float, str]], fy: int) -> float | None:
    """Value for a fiscal year, or None when the tag has no 10-K fact."""
    item = series.get(fy)
    return item[0] if item is not None else None


def _end_date(series: dict[int, tuple[float, str]], fy: int) -> str:
    """Fiscal-year-end date for a fiscal year, or "" when unknown."""
    item = series.get(fy)
    return item[1] if item is not None else ""


def fetch_live(raw_dir: Path) -> dict[str, Any]:
    """Download the 6 companyfacts JSONs + 2 FRED CSVs into ``data/raw``.

    Returns a fetch report ``{ticker_or_series: {bytes, ...}}``.
    """
    report: dict[str, Any] = {}
    for company in COMPANIES:
        ticker = company["ticker"]
        url = EDGAR_FACTS_URL.format(cik=company["cik"])
        facts = _get_json(url)
        path = raw_dir / f"{ticker}_companyfacts.json"
        path.write_text(json.dumps(facts), encoding="utf-8")
        report[ticker] = {"bytes": path.stat().st_size, "url": url}
        time.sleep(0.6)
    for series in FRED_SERIES:
        url = FRED_URL.format(series=series)
        text = _get_text(url)
        path = raw_dir / f"{series}.csv"
        path.write_text(text, encoding="utf-8")
        report[series] = {"bytes": path.stat().st_size, "url": url}
        time.sleep(1.0)
    return report


def load_cached(raw_dir: Path) -> dict[str, dict[str, Any]]:
    """Load the 6 companyfacts JSONs from the cache (no network)."""
    facts_by_ticker: dict[str, dict[str, Any]] = {}
    for company in COMPANIES:
        ticker = company["ticker"]
        path = raw_dir / f"{ticker}_companyfacts.json"
        if not path.exists():
            raise FileNotFoundError(f"cached raw file missing: {path}")
        facts_by_ticker[ticker] = json.loads(path.read_text(encoding="utf-8"))
    return facts_by_ticker


def build_synthetic_panel() -> pd.DataFrame:
    """Clearly-labelled synthetic fallback panel (seed 42).

    Six fictional companies with plausible FY2019–FY2026 series. Only
    used when the live fetch fails; the pipeline marks the run synthetic
    and writes ``*_synthetic.json`` files, never overwriting real raws.
    """
    rng = np.random.default_rng(42)
    rows: list[dict[str, Any]] = []
    names = ["Alpha", "Beta", "Gamma", "Delta", "Epsilon", "Zeta"]
    for i, name in enumerate(names):
        revenue = float(50_000 + i * 40_000)  # $ millions
        equity = revenue * 0.5
        assets = revenue * 1.2
        for fy in range(FY_MIN, FY_MAX + 1):
            growth = 0.05 + float(rng.normal(0, 0.03))
            revenue *= 1 + growth
            net_margin_v = float(np.clip(0.15 + rng.normal(0, 0.03), 0.05, 0.30))
            rows.append(
                {
                    "ticker": f"SYN{i + 1}",
                    "company": f"{name} Synthetic Corp",
                    "fiscal_year": fy,
                    "fy_end_date": f"{fy}-12-31",
                    "revenue": revenue,
                    "net_income": revenue * net_margin_v,
                    "gross_profit": revenue * 0.45,
                    "gross_profit_derived": False,
                    "operating_income": revenue * 0.22,
                    "total_assets": assets * (1 + 0.04 * (fy - FY_MIN)),
                    "current_assets": assets * 0.4,
                    "current_liabilities": assets * 0.25,
                    "total_liabilities": assets * 0.5,
                    "liabilities_derived": False,
                    "equity": equity,
                    "equity_derived": False,
                    "long_term_debt": equity * 0.4,
                    "cash": revenue * 0.1,
                    "operating_cash_flow": revenue * 0.2,
                    "capex": revenue * 0.05,
                    "interest_expense": equity * 0.02,
                    "inventory": revenue * 0.08,
                    "receivables": revenue * 0.1,
                    "ppe": assets * 0.4,
                    "retained_earnings": equity * 0.6,
                }
            )
    return pd.DataFrame(rows)


def build_annual_facts(facts_by_ticker: dict[str, dict[str, Any]]) -> pd.DataFrame:
    """Build the annual facts panel from the cached/live companyfacts."""
    rows: list[dict[str, Any]] = []
    for company in COMPANIES:
        ticker = company["ticker"]
        facts = facts_by_ticker[ticker]
        # Each tag's annual series is selected once per company (the
        # companyfacts JSONs are multi-MB; re-selecting per year is slow).
        series: dict[str, dict[int, tuple[float, str]]] = {}
        for tag in (
            TAG_REVENUE,
            TAG_REVENUE_FALLBACK,
            TAG_NET_INCOME,
            TAG_GROSS_PROFIT,
            TAG_OPERATING_INCOME,
            TAG_ASSETS,
            TAG_CURRENT_ASSETS,
            TAG_CURRENT_LIABILITIES,
            TAG_LIABILITIES,
            TAG_EQUITY,
            TAG_EQUITY_FALLBACK,
            TAG_LONG_TERM_DEBT,
            TAG_CASH,
            TAG_OCF,
            TAG_CAPEX,
            TAG_CAPEX_FALLBACK,
            TAG_COST_OF_GOODS,
            TAG_COST_OF_REVENUE,
            TAG_INTEREST,
            TAG_INVENTORY,
            TAG_RECEIVABLES,
            TAG_PPE,
            TAG_RETAINED_EARNINGS,
        ):
            series[tag] = select_annual(facts, tag)
        revenue = dict(series[TAG_REVENUE])
        for fy, item in series[TAG_REVENUE_FALLBACK].items():
            revenue.setdefault(fy, item)
        assets = series[TAG_ASSETS]
        equity_series = dict(series[TAG_EQUITY])
        for fy, item in series[TAG_EQUITY_FALLBACK].items():
            equity_series.setdefault(fy, item)
        liabilities = series[TAG_LIABILITIES]
        fys = sorted(set(revenue) | set(assets) | set(equity_series))
        for fy in fys:
            total_assets = _value(assets, fy)
            revenue_v = _value(revenue, fy)
            equity_v = _value(equity_series, fy)
            equity_derived = False
            if equity_v is None and total_assets is not None:
                liab_raw = _value(liabilities, fy)
                if liab_raw is not None:
                    equity_v = total_assets - liab_raw
                    equity_derived = True
            liab_v = _value(liabilities, fy)
            liabilities_derived = False
            if liab_v is None and total_assets is not None and equity_v is not None:
                liab_v = total_assets - equity_v
                liabilities_derived = True
            gross_profit = _value(series[TAG_GROSS_PROFIT], fy)
            gross_profit_derived = False
            if gross_profit is None and revenue_v is not None:
                cost = _value(series[TAG_COST_OF_GOODS], fy)
                if cost is None:
                    cost = _value(series[TAG_COST_OF_REVENUE], fy)
                if cost is not None:
                    gross_profit = revenue_v - cost
                    gross_profit_derived = True
            capex = _value(series[TAG_CAPEX], fy)
            if capex is None:
                capex = _value(series[TAG_CAPEX_FALLBACK], fy)
            rows.append(
                {
                    "ticker": ticker,
                    "company": company["name"],
                    "fiscal_year": fy,
                    "fy_end_date": _end_date(revenue, fy) or _end_date(assets, fy),
                    "revenue": revenue_v,
                    "net_income": _value(series[TAG_NET_INCOME], fy),
                    "gross_profit": gross_profit,
                    "gross_profit_derived": gross_profit_derived,
                    "operating_income": _value(series[TAG_OPERATING_INCOME], fy),
                    "total_assets": total_assets,
                    "current_assets": _value(series[TAG_CURRENT_ASSETS], fy),
                    "current_liabilities": _value(series[TAG_CURRENT_LIABILITIES], fy),
                    "total_liabilities": liab_v,
                    "liabilities_derived": liabilities_derived,
                    "equity": equity_v,
                    "equity_derived": equity_derived,
                    "long_term_debt": _value(series[TAG_LONG_TERM_DEBT], fy),
                    "cash": _value(series[TAG_CASH], fy),
                    "operating_cash_flow": _value(series[TAG_OCF], fy),
                    "capex": capex,
                    "interest_expense": _value(series[TAG_INTEREST], fy),
                    "inventory": _value(series[TAG_INVENTORY], fy),
                    "receivables": _value(series[TAG_RECEIVABLES], fy),
                    "ppe": _value(series[TAG_PPE], fy),
                    "retained_earnings": _value(series[TAG_RETAINED_EARNINGS], fy),
                }
            )
    frame = pd.DataFrame(rows)
    frame = frame.sort_values(["ticker", "fiscal_year"]).reset_index(drop=True)
    return frame


def build_ratios(facts: pd.DataFrame) -> pd.DataFrame:
    """Compute every ratio in brief §3 from the annual facts panel."""
    rows: list[dict[str, Any]] = []
    for ticker, group in facts.groupby("ticker"):
        group = group.sort_values("fiscal_year")
        prev_revenue: float | None = None
        for _, row in group.iterrows():
            revenue = _opt_float(row["revenue"])
            net_income = _opt_float(row["net_income"])
            gross_profit = _opt_float(row["gross_profit"])
            op_income = _opt_float(row["operating_income"])
            assets = _opt_float(row["total_assets"])
            ca = _opt_float(row["current_assets"])
            cl = _opt_float(row["current_liabilities"])
            liab = _opt_float(row["total_liabilities"])
            equity = _opt_float(row["equity"])
            lt_debt = _opt_float(row["long_term_debt"])
            ocf = _opt_float(row["operating_cash_flow"])
            capex = _opt_float(row["capex"])
            interest = _opt_float(row["interest_expense"])
            inventory = _opt_float(row["inventory"])
            cr = current_ratio(ca, cl)
            qr = quick_ratio(ca, inventory, cl)
            rows.append(
                {
                    "ticker": ticker,
                    "company": row["company"],
                    "fiscal_year": int(row["fiscal_year"]),
                    "revenue_growth": revenue_growth(revenue, prev_revenue),
                    "gross_margin": gross_margin(gross_profit, revenue),
                    "operating_margin": operating_margin(op_income, revenue),
                    "net_margin": net_margin(net_income, revenue),
                    "roe": roe(net_income, equity),
                    "roa": roa(net_income, assets),
                    "current_ratio": cr,
                    "quick_ratio": qr,
                    "quick_ratio_equals_current": bool(
                        inventory is None and cr is not None
                    ),
                    "debt_to_equity": debt_to_equity(lt_debt, equity),
                    "total_leverage": total_leverage(liab, assets),
                    "interest_coverage": interest_coverage(op_income, interest),
                    "ocf_margin": ocf_margin(ocf, revenue),
                    "free_cash_flow": free_cash_flow(ocf, capex),
                }
            )
            prev_revenue = revenue
    frame = pd.DataFrame(rows)
    frame = frame.sort_values(["ticker", "fiscal_year"]).reset_index(drop=True)
    return frame


def build_zscore(facts: pd.DataFrame) -> pd.DataFrame:
    """Altman Z' components, score, band and health label per company-year."""
    rows: list[dict[str, Any]] = []
    for _, row in facts.iterrows():
        assets = _opt_float(row["total_assets"])
        ca = _opt_float(row["current_assets"])
        cl = _opt_float(row["current_liabilities"])
        re_ = _opt_float(row["retained_earnings"])
        ebit = _opt_float(row["operating_income"])
        equity = _opt_float(row["equity"])
        liab = _opt_float(row["total_liabilities"])
        revenue = _opt_float(row["revenue"])
        wc = None if ca is None or cl is None else ca - cl
        z = altman_zprime(wc, re_, ebit, equity, liab, revenue, assets)
        band = zprime_band(z)
        cr = current_ratio(ca, cl)
        dte = debt_to_equity(_opt_float(row["long_term_debt"]), equity)
        x1 = None if wc is None or assets in (None, 0) else wc / assets
        x2 = None if re_ is None or assets in (None, 0) else re_ / assets
        x3 = None if ebit is None or assets in (None, 0) else ebit / assets
        x4 = None if equity is None or liab in (None, 0) else equity / liab
        x5 = None if revenue is None or assets in (None, 0) else revenue / assets
        rows.append(
            {
                "ticker": row["ticker"],
                "company": row["company"],
                "fiscal_year": int(row["fiscal_year"]),
                "x1_working_capital_assets": x1,
                "x2_retained_earnings_assets": x2,
                "x3_ebit_assets": x3,
                "x4_equity_liabilities": x4,
                "x5_revenue_assets": x5,
                "zprime": z,
                "band": band,
                "health_label": health_label(band, cr, dte),
            }
        )
    frame = pd.DataFrame(rows)
    frame = frame.sort_values(["ticker", "fiscal_year"]).reset_index(drop=True)
    return frame


def _opt_float(value: Any) -> float | None:
    """Pandas cell -> float or None (NaN counts as missing)."""
    if value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if pd.isna(number):
        return None
    return number


def build_macro_annual(raw_dir: Path) -> pd.DataFrame:
    """Annual averages of DGS10 (daily) and BAA (monthly) from raw CSVs."""
    frames: dict[str, pd.DataFrame] = {}
    for series in FRED_SERIES:
        path = raw_dir / f"{series}.csv"
        frame = pd.read_csv(path)
        # fredgraph.csv headers are positional: first column is the date,
        # second is the series value (header is "observation_date,<SERIES>").
        frame = frame.rename(
            columns={frame.columns[0]: "DATE", frame.columns[1]: "VALUE"}
        )
        frame["DATE"] = pd.to_datetime(frame["DATE"])
        frame["VALUE"] = pd.to_numeric(frame["VALUE"], errors="coerce")
        frame = frame.dropna(subset=["VALUE"])
        frame["year"] = frame["DATE"].dt.year
        frames[series] = frame
    dgs = frames["DGS10"].groupby("year")["VALUE"].mean().rename("dgs10_avg")
    baa = frames["BAA"].groupby("year")["VALUE"].mean().rename("baa_avg")
    out = pd.concat([dgs, baa], axis=1)
    out = out.loc[FY_MIN:FY_MAX].reset_index()
    out["baa_dgs10_spread"] = out["baa_avg"] - out["dgs10_avg"]
    return out


def build_company_summary(
    facts: pd.DataFrame, ratios: pd.DataFrame, zscore: pd.DataFrame
) -> pd.DataFrame:
    """Latest filed year per company with the headline ratios + Z' band."""
    rows: list[dict[str, Any]] = []
    for ticker, group in facts.groupby("ticker"):
        latest = group.sort_values("fiscal_year").iloc[-1]
        fy = int(latest["fiscal_year"])
        r = ratios[(ratios["ticker"] == ticker) & (ratios["fiscal_year"] == fy)].iloc[0]
        z = zscore[(zscore["ticker"] == ticker) & (zscore["fiscal_year"] == fy)].iloc[0]
        first = group.sort_values("fiscal_year").iloc[0]
        rows.append(
            {
                "ticker": ticker,
                "company": latest["company"],
                "latest_fy": fy,
                "fy_end_date": latest["fy_end_date"],
                "revenue_latest": _opt_float(latest["revenue"]),
                "revenue_fy2019": _opt_float(first["revenue"]),
                "revenue_cagr_fy2019_latest": cagr(
                    _opt_float(first["revenue"]),
                    _opt_float(latest["revenue"]),
                    fy - int(first["fiscal_year"]),
                ),
                "revenue_growth_latest": _opt_float(r["revenue_growth"]),
                "net_margin_latest": _opt_float(r["net_margin"]),
                "operating_margin_latest": _opt_float(r["operating_margin"]),
                "gross_margin_latest": _opt_float(r["gross_margin"]),
                "current_ratio_latest": _opt_float(r["current_ratio"]),
                "debt_to_equity_latest": _opt_float(r["debt_to_equity"]),
                "interest_coverage_latest": _opt_float(r["interest_coverage"]),
                "ocf_margin_latest": _opt_float(r["ocf_margin"]),
                "zprime_latest": _opt_float(z["zprime"]),
                "band_latest": z["band"],
                "health_label_latest": z["health_label"],
            }
        )
    frame = pd.DataFrame(rows)
    frame = frame.sort_values("ticker").reset_index(drop=True)
    return frame


def build_summary_stats(
    facts: pd.DataFrame, ratios: pd.DataFrame, zscore: pd.DataFrame
) -> pd.DataFrame:
    """Small table of headline numbers for the README / insights."""
    latest_idx = facts.groupby("ticker")["fiscal_year"].idxmax()
    latest_facts = facts.loc[latest_idx]
    latest_total = float(latest_facts["revenue"].sum())
    latest_ratios = ratios.loc[ratios.groupby("ticker")["fiscal_year"].idxmax()]
    latest_z = zscore.loc[zscore.groupby("ticker")["fiscal_year"].idxmax()]
    best_margin_row = latest_ratios.loc[latest_ratios["net_margin"].idxmax()]
    best_current_row = latest_ratios.loc[latest_ratios["current_ratio"].idxmax()]
    lowest_dte_row = latest_ratios.loc[latest_ratios["debt_to_equity"].idxmin()]
    rows: list[dict[str, Any]] = [
        {"metric": "n_companies", "value": len(facts["ticker"].unique())},
        {"metric": "n_company_years", "value": len(facts)},
        {"metric": "fy_min", "value": FY_MIN},
        {"metric": "fy_max", "value": FY_MAX},
        {"metric": "latest_year_combined_revenue_usd", "value": latest_total},
        {
            "metric": "highest_net_margin_latest_ticker",
            "value": str(best_margin_row["ticker"]),
        },
        {
            "metric": "highest_net_margin_latest",
            "value": float(best_margin_row["net_margin"]),
        },
        {
            "metric": "highest_current_ratio_latest_ticker",
            "value": str(best_current_row["ticker"]),
        },
        {
            "metric": "highest_current_ratio_latest",
            "value": float(best_current_row["current_ratio"]),
        },
        {
            "metric": "lowest_debt_to_equity_latest_ticker",
            "value": str(lowest_dte_row["ticker"]),
        },
        {
            "metric": "lowest_debt_to_equity_latest",
            "value": float(lowest_dte_row["debt_to_equity"]),
        },
        {
            "metric": "n_safe_band_latest",
            "value": int((latest_z["band"] == "Safe").sum()),
        },
        {
            "metric": "n_grey_band_latest",
            "value": int((latest_z["band"] == "Grey zone").sum()),
        },
        {
            "metric": "n_distress_band_latest",
            "value": int((latest_z["band"] == "Distress zone").sum()),
        },
    ]
    return pd.DataFrame(rows)


def build_sqlite(
    db_path: Path,
    facts: pd.DataFrame,
    ratios: pd.DataFrame,
    zscore: pd.DataFrame,
) -> None:
    """Write the SQLite database (companies / annual_facts / ratios / zscore)."""
    if db_path.exists():
        db_path.unlink()
    conn = sqlite3.connect(db_path)
    try:
        companies = pd.DataFrame(COMPANIES)[["ticker", "name", "cik", "fy_ends"]]
        companies.to_sql("companies", conn, index=False)
        facts.to_sql("annual_facts", conn, index=False)
        ratios.to_sql("ratios", conn, index=False)
        zscore.to_sql("zscore", conn, index=False)
    finally:
        conn.close()


def _existing_data_source(processed_dir: Path) -> dict[str, Any] | None:
    """Existing data_source.json, if any (used by the offline no-clobber rule)."""
    path = processed_dir / "data_source.json"
    if not path.exists():
        return None
    try:
        return dict(json.loads(path.read_text(encoding="utf-8")))
    except (json.JSONDecodeError, OSError):
        return None


def run(mode: str, root: Path | None = None) -> dict[str, Any]:
    """Run the pipeline in ``live`` / ``offline`` / ``use-cache`` / ``synthetic`` mode.

    Returns a report dict (row counts, source, synthetic flag).
    """
    root = root or project_root()
    raw_dir = root / "data" / "raw"
    processed_dir = root / "data" / "processed"
    raw_dir.mkdir(parents=True, exist_ok=True)
    processed_dir.mkdir(parents=True, exist_ok=True)

    synthetic = mode == "synthetic"
    existing = _existing_data_source(processed_dir)
    fetch_report: dict[str, Any] = {}
    if mode == "live":
        fetch_report = fetch_live(raw_dir)
        facts_by_ticker = load_cached(raw_dir)
        facts = build_annual_facts(facts_by_ticker)
    elif mode in ("offline", "use-cache"):
        facts_by_ticker = load_cached(raw_dir)
        facts = build_annual_facts(facts_by_ticker)
    elif synthetic:
        facts = build_synthetic_panel()
        for i in range(6):
            (raw_dir / f"SYN{i + 1}_synthetic.json").write_text(
                json.dumps({"synthetic": True, "seed": 42, "company": i + 1}),
                encoding="utf-8",
            )
    else:
        raise ValueError(f"unknown mode: {mode}")

    ratios = build_ratios(facts)
    zscore = build_zscore(facts)
    summary = build_company_summary(facts, ratios, zscore)
    macro = (
        build_macro_annual(raw_dir)
        if not synthetic
        else pd.DataFrame(
            {
                "year": list(range(FY_MIN, FY_MAX + 1)),
                "dgs10_avg": [None] * (FY_MAX - FY_MIN + 1),
                "baa_avg": [None] * (FY_MAX - FY_MIN + 1),
                "baa_dgs10_spread": [None] * (FY_MAX - FY_MIN + 1),
            }
        )
    )
    stats = build_summary_stats(facts, ratios, zscore)

    facts.to_csv(processed_dir / "annual_facts.csv", index=False)
    ratios.to_csv(processed_dir / "ratios.csv", index=False)
    zscore.to_csv(processed_dir / "zscore.csv", index=False)
    summary.to_csv(processed_dir / "company_summary.csv", index=False)
    macro.to_csv(processed_dir / "macro_annual.csv", index=False)
    stats.to_csv(processed_dir / "summary_stats.csv", index=False)
    build_sqlite(processed_dir / "financial_health.sqlite", facts, ratios, zscore)

    # data_source.json: offline runs must NOT clobber a live record
    # (Days 2/6 lesson).
    if (
        mode in ("offline", "use-cache")
        and existing is not None
        and existing.get("source") == "live"
    ):
        pass  # leave the live record untouched
    else:
        source_record: dict[str, Any] = {
            "source": (
                "synthetic" if synthetic else ("live" if mode == "live" else "cache")
            ),
            "synthetic": synthetic,
            "seed": 42 if synthetic else None,
            "generated_at_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "fetched_at_utc": (
                datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
                if mode == "live"
                else (existing or {}).get("fetched_at_utc")
            ),
            "companies": (
                [c["ticker"] for c in COMPANIES]
                if not synthetic
                else ["SYN1", "SYN2", "SYN3", "SYN4", "SYN5", "SYN6"]
            ),
            "fy_min": FY_MIN,
            "fy_max": FY_MAX,
            "fetch_report": fetch_report,
            "n_company_years": len(facts),
        }
        (processed_dir / "data_source.json").write_text(
            json.dumps(source_record, indent=2), encoding="utf-8"
        )

    return {
        "mode": mode,
        "synthetic": synthetic,
        "n_company_years": len(facts),
        "n_companies": facts["ticker"].nunique(),
        "fetch_report": fetch_report,
    }


def main() -> None:
    """CLI: ``python -m src.data_pipeline --live | --offline | --use-cache | --synthetic``."""
    parser = argparse.ArgumentParser(description="Day 21 data pipeline")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--live", action="store_true")
    group.add_argument("--offline", action="store_true")
    group.add_argument("--use-cache", action="store_true")
    group.add_argument("--synthetic", action="store_true")
    args = parser.parse_args()
    mode = (
        "live"
        if args.live
        else (
            "offline"
            if args.offline
            else "use-cache" if args.use_cache else "synthetic"
        )
    )
    report = run(mode)
    print(json.dumps(report, indent=2, default=str))


if __name__ == "__main__":
    main()
