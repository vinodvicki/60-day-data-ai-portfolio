"""Day 21 — pipeline tests: selection rule, panel values, offline rebuild.

Tests that need the (git-ignored, 4–5 MB) companyfacts raws skip when a
raw file is absent — the processed CSVs are committed, so the panel
values are still checked from them. The offline rebuild is exercised on
a small fixture tree in a temp dir, never on the real multi-MB raws.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import sqlite3
from pathlib import Path

import pandas as pd
import pytest

from src.data_pipeline import (
    build_synthetic_panel,
    load_cached,
    run,
    select_annual,
)

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
TICKERS = ["AAPL", "MSFT", "NVDA", "AMZN", "WMT", "JNJ"]


def _raws_present() -> bool:
    """True when all 6 verbatim companyfacts JSONs are on disk."""
    return all((RAW / f"{t}_companyfacts.json").exists() for t in TICKERS)


def _facts(tag: str, values: list[tuple[int, str, str, float]]) -> dict[str, object]:
    """Minimal companyfacts-shaped dict for one tag.

    ``values`` is a list of (fy, end, filed, val) tuples.
    """
    return {
        "facts": {
            "us-gaap": {
                tag: {
                    "units": {
                        "USD": [
                            {
                                "fy": fy,
                                "end": end,
                                "filed": filed,
                                "form": "10-K",
                                "fp": "FY",
                                "val": val,
                            }
                            for fy, end, filed, val in values
                        ]
                    }
                }
            }
        }
    }


def test_select_annual_picks_latest_end() -> None:
    facts = _facts(
        "Revenues",
        [
            (2024, "2024-09-28", "2024-11-01", 100.0),
            (2025, "2025-09-27", "2025-10-30", 200.0),
            (2025, "2025-09-27", "2025-11-05", 210.0),  # restated, filed later
        ],
    )
    out = select_annual(facts, "Revenues", 2024, 2025)
    assert out[2024] == (100.0, "2024-09-28")
    assert out[2025] == (210.0, "2025-09-27")  # latest filed wins


def test_select_annual_ignores_quarterly_and_other_forms() -> None:
    facts = _facts(
        "Revenues",
        [(2025, "2025-09-27", "2025-10-30", 200.0)],
    )
    entries = facts["facts"]["us-gaap"]["Revenues"]["units"]["USD"]  # type: ignore[index]
    entries.append(
        {
            "fy": 2025,
            "end": "2025-06-28",
            "filed": "2025-07-30",
            "form": "10-Q",
            "fp": "Q3",
            "val": 999.0,
        }
    )
    entries.append(
        {
            "fy": 2025,
            "end": "2025-09-27",
            "filed": "2025-10-30",
            "form": "10-K",
            "fp": "Q4",
            "val": 888.0,
        }
    )
    out = select_annual(facts, "Revenues", 2025, 2025)
    assert out[2025] == (200.0, "2025-09-27")


def test_select_annual_missing_tag() -> None:
    assert select_annual(_facts("Revenues", []), "GrossProfit", 2019, 2026) == {}


def test_processed_files_exist() -> None:
    for name in (
        "data_source.json",
        "annual_facts.csv",
        "ratios.csv",
        "zscore.csv",
        "company_summary.csv",
        "macro_annual.csv",
        "summary_stats.csv",
        "financial_health.sqlite",
    ):
        assert (PROCESSED / name).exists(), f"missing processed file: {name}"


def test_data_source_is_live_not_synthetic() -> None:
    record = json.loads((PROCESSED / "data_source.json").read_text())
    assert record["source"] == "live"
    assert record["synthetic"] is False
    assert record["companies"] == TICKERS
    assert record["n_company_years"] == 46


def test_panel_shape_and_window() -> None:
    facts = pd.read_csv(PROCESSED / "annual_facts.csv")
    assert len(facts) == 46
    assert sorted(facts["ticker"].unique()) == sorted(TICKERS)
    assert facts["fiscal_year"].min() == 2019
    assert facts["fiscal_year"].max() == 2026
    # AMZN/JNJ end FY2025 (FY2026 10-Ks not yet filed); the rest end FY2026.
    latest = facts.groupby("ticker")["fiscal_year"].max().to_dict()
    assert latest == {
        "AAPL": 2026,
        "MSFT": 2026,
        "NVDA": 2026,
        "AMZN": 2025,
        "WMT": 2026,
        "JNJ": 2025,
    }


def test_apple_revenue_matches_reported_filings() -> None:
    # AAPL 10-K reported revenue: FY2024 USD 391,035m; FY2025 USD 416,161m.
    facts = pd.read_csv(PROCESSED / "annual_facts.csv")
    aapl = facts[facts["ticker"] == "AAPL"].set_index("fiscal_year")
    assert float(aapl.loc[2024, "revenue"]) == pytest.approx(391035000000.0)
    assert float(aapl.loc[2025, "revenue"]) == pytest.approx(416161000000.0)


def test_known_tag_gaps_are_empty_not_zero() -> None:
    facts = pd.read_csv(PROCESSED / "annual_facts.csv")
    jnj = facts[facts["ticker"] == "JNJ"]
    assert jnj["operating_income"].isna().all()  # no operating-income tag
    assert jnj["equity"].notna().all()  # via the including-NCI fallback tag
    wmt = facts[facts["ticker"] == "WMT"]
    assert wmt["interest_expense"].isna().all()
    assert wmt["gross_profit"].notna().all()  # derived from CostOfRevenue
    assert bool(wmt["gross_profit_derived"].all())
    amzn = facts[facts["ticker"] == "AMZN"]
    assert bool(amzn["gross_profit_derived"].all())
    assert bool(amzn["liabilities_derived"].all())
    nvda = facts[facts["ticker"] == "NVDA"]
    assert nvda[nvda["fiscal_year"] <= 2020]["long_term_debt"].isna().all()
    assert nvda[nvda["fiscal_year"] >= 2024]["capex"].notna().all()
    assert nvda[nvda["fiscal_year"] <= 2023]["capex"].isna().all()


def test_ratios_spot_values() -> None:
    ratios = pd.read_csv(PROCESSED / "ratios.csv")
    nvda26 = ratios[
        (ratios["ticker"] == "NVDA") & (ratios["fiscal_year"] == 2026)
    ].iloc[0]
    assert float(nvda26["revenue_growth"]) == pytest.approx(0.654735, abs=1e-6)
    assert float(nvda26["net_margin"]) == pytest.approx(0.556025, abs=1e-6)
    assert float(nvda26["current_ratio"]) == pytest.approx(3.905264, abs=1e-6)
    wmt26 = ratios[(ratios["ticker"] == "WMT") & (ratios["fiscal_year"] == 2026)].iloc[
        0
    ]
    assert float(wmt26["current_ratio"]) == pytest.approx(0.789753, abs=1e-6)
    assert pd.isna(wmt26["interest_coverage"])
    jnj25 = ratios[(ratios["ticker"] == "JNJ") & (ratios["fiscal_year"] == 2025)].iloc[
        0
    ]
    assert pd.isna(jnj25["operating_margin"])


def test_zscore_bands_latest() -> None:
    zscore = pd.read_csv(PROCESSED / "zscore.csv")
    latest = zscore.loc[zscore.groupby("ticker")["fiscal_year"].idxmax()]
    bands = latest.set_index("ticker")["band"].to_dict()
    assert bands == {
        "AAPL": "Grey zone",
        "MSFT": "Grey zone",
        "NVDA": "Safe",
        "AMZN": "Grey zone",
        "WMT": "Safe",
        "JNJ": "not available",
    }
    nvda = latest.set_index("ticker").loc["NVDA"]
    assert float(nvda["zprime"]) == pytest.approx(5.261276, abs=1e-6)


def test_macro_annual() -> None:
    macro = pd.read_csv(PROCESSED / "macro_annual.csv")
    assert list(macro["year"]) == list(range(2019, 2027))
    assert float(
        macro.loc[macro["year"] == 2025, "dgs10_avg"].iloc[0]
    ) == pytest.approx(4.293213, abs=1e-6)
    assert float(macro.loc[macro["year"] == 2025, "baa_avg"].iloc[0]) == pytest.approx(
        5.998333, abs=1e-6
    )


def test_sqlite_tables() -> None:
    conn = sqlite3.connect(PROCESSED / "financial_health.sqlite")
    try:
        tables = {
            row[0]
            for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
        }
        assert {"companies", "annual_facts", "ratios", "zscore"} <= tables
        assert conn.execute("SELECT COUNT(*) FROM annual_facts").fetchone()[0] == 46
        assert conn.execute("SELECT COUNT(*) FROM companies").fetchone()[0] == 6
        assert conn.execute("SELECT COUNT(*) FROM ratios").fetchone()[0] == 46
        assert conn.execute("SELECT COUNT(*) FROM zscore").fetchone()[0] == 46
    finally:
        conn.close()


def test_offline_run_reproduces_panel(tmp_path: Path) -> None:
    """Offline rebuild from a small fixture cache: processed files are
    byte-identical on a second run and data_source.json is not clobbered.
    """
    day = tmp_path / "day"
    (day / "data" / "raw").mkdir(parents=True)
    (day / "data" / "processed").mkdir(parents=True)
    # Minimal fixture cache: 2 companies x 2 years, AAPL-shaped tags.
    for ticker, cik in (("AAPL", "0000320193"), ("MSFT", "0000789019")):
        facts = {
            "entityName": ticker,
            "facts": {
                "us-gaap": {
                    tag: {
                        "units": {
                            "USD": [
                                {
                                    "fy": fy,
                                    "end": f"{fy}-12-31",
                                    "filed": f"{fy + 1}-02-01",
                                    "form": "10-K",
                                    "fp": "FY",
                                    "val": val,
                                }
                                for fy, val in values
                            ]
                        }
                    }
                    for tag, values in {
                        "RevenueFromContractWithCustomerExcludingAssessedTax": [
                            (2024, 100.0),
                            (2025, 110.0),
                        ],
                        "NetIncomeLoss": [(2024, 10.0), (2025, 12.0)],
                        "GrossProfit": [(2024, 40.0), (2025, 44.0)],
                        "OperatingIncomeLoss": [(2024, 20.0), (2025, 22.0)],
                        "Assets": [(2024, 200.0), (2025, 210.0)],
                        "AssetsCurrent": [(2024, 80.0), (2025, 84.0)],
                        "LiabilitiesCurrent": [(2024, 50.0), (2025, 52.0)],
                        "Liabilities": [(2024, 120.0), (2025, 126.0)],
                        "StockholdersEquity": [(2024, 80.0), (2025, 84.0)],
                        "LongTermDebtNoncurrent": [(2024, 40.0), (2025, 42.0)],
                        "CashAndCashEquivalentsAtCarryingValue": [
                            (2024, 30.0),
                            (2025, 33.0),
                        ],
                        "NetCashProvidedByUsedInOperatingActivities": [
                            (2024, 25.0),
                            (2025, 27.0),
                        ],
                        "PaymentsToAcquirePropertyPlantAndEquipment": [
                            (2024, 5.0),
                            (2025, 6.0),
                        ],
                        "InterestExpense": [(2024, 2.0), (2025, 2.0)],
                        "InventoryNet": [(2024, 10.0), (2025, 11.0)],
                        "RetainedEarningsAccumulatedDeficit": [
                            (2024, 60.0),
                            (2025, 66.0),
                        ],
                    }.items()
                }
            },
        }
        (day / "data" / "raw" / f"{ticker}_companyfacts.json").write_text(
            json.dumps(facts)
        )
    # The other 4 companies get the same minimal cache (values differ by ticker).
    for ticker in ("NVDA", "AMZN", "WMT", "JNJ"):
        shutil.copy(
            day / "data" / "raw" / "AAPL_companyfacts.json",
            day / "data" / "raw" / f"{ticker}_companyfacts.json",
        )
    for series in ("DGS10", "BAA"):
        shutil.copy(RAW / f"{series}.csv", day / "data" / "raw" / f"{series}.csv")
    report = run("offline", root=day)
    assert report["n_company_years"] == 12
    processed = day / "data" / "processed"
    # Pin a fake LIVE record, then re-run offline: the Days 2/6 rule says
    # an offline run must NOT clobber a live data_source.json.
    live_record = {
        "source": "live",
        "synthetic": False,
        "generated_at_utc": "2026-11-28T00:00:00Z",
        "fetched_at_utc": "2026-11-28T00:00:00Z",
        "companies": TICKERS,
    }
    (processed / "data_source.json").write_text(json.dumps(live_record, indent=2))
    hashes_before = {
        p.name: hashlib.md5(p.read_bytes()).hexdigest() for p in processed.glob("*.csv")
    }
    source_before = (processed / "data_source.json").read_bytes()
    run("offline", root=day)
    hashes_after = {
        p.name: hashlib.md5(p.read_bytes()).hexdigest() for p in processed.glob("*.csv")
    }
    assert hashes_before == hashes_after
    assert (processed / "data_source.json").read_bytes() == source_before
    assert json.loads(source_before)["source"] == "live"


def test_synthetic_panel_shape() -> None:
    frame = build_synthetic_panel()
    assert len(frame) == 48
    assert sorted(frame["ticker"].unique()) == [
        "SYN1",
        "SYN2",
        "SYN3",
        "SYN4",
        "SYN5",
        "SYN6",
    ]
    assert frame["revenue"].gt(0).all()


@pytest.mark.skipif(
    not _raws_present(), reason="verbatim companyfacts raws not on disk"
)
def test_manifest_matches_downloaded_raws() -> None:
    manifest = json.loads((RAW / "companyfacts_manifest.json").read_text())
    for name, entry in manifest["files"].items():
        path = RAW / name
        assert path.stat().st_size == entry["bytes"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == entry["sha256"]


@pytest.mark.skipif(
    not _raws_present(), reason="verbatim companyfacts raws not on disk"
)
def test_load_cached_reads_all_six() -> None:
    facts = load_cached(RAW)
    assert sorted(facts) == sorted(TICKERS)
    for ticker in TICKERS:
        assert facts[ticker]["facts"]["us-gaap"]
