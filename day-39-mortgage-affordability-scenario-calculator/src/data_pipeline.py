"""Day 39 pipeline: FRED PMMS fetch + Day 37 state inputs -> CSVs.

Live mode downloads the two verified FRED fredgraph.csv series
(research_brief.md §1.1, no key), merges them into the committed slim
extract, re-derives the 51-state input extract from the sibling Day 37
committed processed file when present (asserting equality with the
committed extract), records provenance in ``data/data_source.json``,
then builds every processed CSV from the raw extracts re-read from
disk. Offline mode rebuilds processed CSVs from committed raw only,
byte-identically, and never touches ``data_source.json``.
No synthetic mode: scenario arithmetic on invented prices is pointless.

CLI:
    python src/data_pipeline.py              # live fetch -> CSVs
    python src/data_pipeline.py --offline    # rebuild from committed raw
    python src/data_pipeline.py --use-cache  # alias of --offline
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import sys
import time
import urllib.error
import urllib.request
from datetime import date
from pathlib import Path
from typing import Any

import pandas as pd

try:
    from src import scenarios
except ImportError:  # pragma: no cover - direct script execution
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from src import scenarios

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
RATES_PATH = RAW_DIR / "fred_mortgage_rates_weekly.csv"
STATES_PATH = RAW_DIR / "state_inputs_2025.csv"
DATA_SOURCE_PATH = ROOT / "data" / "data_source.json"
DAY37_STATES = (
    ROOT.parent
    / "day-37-housing-affordability-dashboard"
    / "data"
    / "processed"
    / "state_affordability_annual.csv"
)
FRED_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={series}&cosd=2024-01-01"
# Stdlib urllib + honest UA: on 2026-12-16 FRED stalled >60s for
# requests/browser-UA clients but answered urllib in ~9s (brief §1.1).
USER_AGENT = "60-day-data-ai-portfolio/1.0 (educational; Day 39 pipeline)"


def sha256_hex(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def fetch_series(series: str, attempts: int = 3) -> bytes:
    """GET one FRED series CSV with retry/backoff (brief §1.1)."""
    url = FRED_URL.format(series=series)
    last_error: Exception | None = None
    for attempt in range(attempts):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(request, timeout=60) as response:
                return bytes(response.read())
        except (urllib.error.URLError, TimeoutError) as error:  # retry
            last_error = error
            if attempt < attempts - 1:
                time.sleep(2**attempt)
    raise RuntimeError(f"FRED {series} unreachable after {attempts}: {last_error}")


def parse_series(payload: bytes, series: str) -> pd.DataFrame:
    frame = pd.read_csv(io.BytesIO(payload))
    frame.columns = ["date", series]
    frame[series] = pd.to_numeric(frame[series], errors="coerce")
    return frame.dropna().reset_index(drop=True)


def build_rates(payload30: bytes, payload15: bytes) -> pd.DataFrame:
    f30 = parse_series(payload30, "MORTGAGE30US")
    f15 = parse_series(payload15, "MORTGAGE15US")
    merged = f30.merge(f15, on="date", how="inner").rename(
        columns={"MORTGAGE30US": "rate_30yr_pct", "MORTGAGE15US": "rate_15yr_pct"}
    )
    if len(merged) < 100:
        raise ValueError(f"merged PMMS rows {len(merged)} < 100 anchor")
    return merged.sort_values("date").reset_index(drop=True)


def derive_state_inputs(day37: pd.DataFrame) -> pd.DataFrame:
    """2025 slice of Day 37's committed state table (brief §1.2)."""
    sub = day37[day37["year"] == 2025].copy()
    if len(sub) != 51:
        raise ValueError(f"Day 37 2025 rows {len(sub)} != 51")
    out = pd.DataFrame(
        {
            "state": sub["state"].to_numpy(),
            "state_abbr": sub["state_abbr"].to_numpy(),
            "zhvi_dec_2025_usd": sub["zhvi_dec_usd"].round(2).to_numpy(),
            "acs_median_hh_income_2025_usd": sub["acs_median_hh_income_usd"].to_numpy(),
            "acs_income_moe_2025_usd": sub["acs_income_moe_usd"].to_numpy(),
        }
    )
    return out.sort_values("state_abbr").reset_index(drop=True)


def build_processed(
    rates: pd.DataFrame, states: pd.DataFrame
) -> dict[str, pd.DataFrame]:
    rate_30 = float(rates["rate_30yr_pct"].iloc[-1]) / 100.0
    rate_15 = float(rates["rate_15yr_pct"].iloc[-1]) / 100.0
    rate_date = str(rates["date"].iloc[-1])
    price, income = scenarios.reference_home(states)
    table = scenarios.state_scenarios(states, rate_30)
    grid = scenarios.sensitivity_grid(price, income, rate_30)
    return {
        "state_scenarios": table,
        "sensitivity_grid": grid,
        "tornado_sensitivity": scenarios.tornado(price, income, rate_30),
        "stress_scenarios": scenarios.stress_scenarios(states, price, income, rate_30),
        "amortisation_reference": scenarios.amortisation_reference(price, rate_30),
        "elasticity_regression": scenarios.elasticity_regression(table, grid),
        "rate_history_summary": scenarios.rate_history_summary(rates),
        "scenario_comparison": scenarios.scenario_comparison(
            price, income, rate_30, rate_15
        ),
        "max_price_by_income": scenarios.max_price_by_income(rate_30),
        "assumptions": scenarios.assumptions_table(rate_30, rate_15, rate_date),
    }


def write_processed(frames: dict[str, pd.DataFrame]) -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    for name, frame in frames.items():
        frame.to_csv(PROCESSED_DIR / f"{name}.csv", index=False)


def load_raw() -> tuple[pd.DataFrame, pd.DataFrame]:
    rates = pd.read_csv(RATES_PATH, dtype={"date": str})
    states = pd.read_csv(STATES_PATH)
    return rates, states


def run_offline() -> dict[str, pd.DataFrame]:
    rates, states = load_raw()
    frames = build_processed(rates, states)
    write_processed(frames)
    return frames


def run_live() -> dict[str, Any]:
    payload30 = fetch_series("MORTGAGE30US")
    payload15 = fetch_series("MORTGAGE15US")
    rates = build_rates(payload30, payload15)
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    rates.to_csv(RATES_PATH, index=False)
    states_note = "committed extract kept (Day 37 sibling not present)"
    if DAY37_STATES.exists():
        derived = derive_state_inputs(pd.read_csv(DAY37_STATES))
        if STATES_PATH.exists():
            committed = pd.read_csv(STATES_PATH)
            pd.testing.assert_frame_equal(
                derived.reset_index(drop=True),
                committed.reset_index(drop=True),
                check_dtype=False,
            )
            states_note = "re-derived from Day 37, identical to committed extract"
        else:
            derived.to_csv(STATES_PATH, index=False)
            states_note = "derived from Day 37 committed processed file"
    elif not STATES_PATH.exists():
        raise RuntimeError("no state inputs: Day 37 file and committed extract absent")
    rates_disk, states_disk = load_raw()
    frames = build_processed(rates_disk, states_disk)
    write_processed(frames)
    provenance: dict[str, Any] = {
        "synthetic": False,
        "download_date": date.today().isoformat(),
        "sources": [
            {
                "name": "Freddie Mac PMMS 30-yr via FRED MORTGAGE30US",
                "url": FRED_URL.format(series="MORTGAGE30US"),
                "bytes": len(payload30),
                "sha256": sha256_hex(payload30),
            },
            {
                "name": "Freddie Mac PMMS 15-yr via FRED MORTGAGE15US",
                "url": FRED_URL.format(series="MORTGAGE15US"),
                "bytes": len(payload15),
                "sha256": sha256_hex(payload15),
            },
            {
                "name": "State typical price + income (Day 37 verified inputs)",
                "detail": (
                    "2025 slice of day-37-housing-affordability-dashboard/"
                    "data/processed/state_affordability_annual.csv: Zillow "
                    "ZHVI state Dec-2025 typical value + Census ACS 1-year "
                    "2025 median household income (B19013). Original URLs "
                    "and hashes: Day 37 data/data_source.json."
                ),
                "zhvi_url": (
                    "https://files.zillowstatic.com/research/public_csvs/"
                    "zhvi/State_zhvi_uc_sfrcondo_tier_0.33_0.67_sm_sa_month.csv"
                ),
                "acs_url_pattern": (
                    "https://www2.census.gov/programs-surveys/acs/"
                    "summary_file/2025/table-based-SF/data/1YRData/"
                    "acsdt1y2025-b19013.dat"
                ),
            },
        ],
        "committed_extracts": [
            "data/raw/fred_mortgage_rates_weekly.csv",
            "data/raw/state_inputs_2025.csv",
        ],
        "rates_rows": len(rates_disk),
        "rates_window": [
            str(rates_disk["date"].iloc[0]),
            str(rates_disk["date"].iloc[-1]),
        ],
        "latest_rate_30yr_pct": float(rates_disk["rate_30yr_pct"].iloc[-1]),
        "latest_rate_15yr_pct": float(rates_disk["rate_15yr_pct"].iloc[-1]),
        "state_inputs_note": states_note,
        "attribution": (
            "Mortgage rates: Freddie Mac Primary Mortgage Market Survey "
            "via FRED (Federal Reserve Bank of St. Louis). Prices: Zillow "
            "Research ZHVI. Income: U.S. Census Bureau ACS 1-year 2025."
        ),
        "notes": (
            "Tax/insurance/PMI/HOA are labelled scenario assumptions, "
            "not data (see data/processed/assumptions.csv). PMMS is a "
            "survey average for prime conforming borrowers, not a quote."
        ),
    }
    DATA_SOURCE_PATH.write_text(json.dumps(provenance, indent=2) + "\n")
    return provenance


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--use-cache", action="store_true")
    args = parser.parse_args(argv)
    if args.offline or args.use_cache:
        frames = run_offline()
        print(f"offline rebuild: {len(frames)} processed CSVs")
    else:
        provenance = run_live()
        print(
            "live build: rates "
            f"{provenance['rates_window']} latest 30yr "
            f"{provenance['latest_rate_30yr_pct']}% 15yr "
            f"{provenance['latest_rate_15yr_pct']}%"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
