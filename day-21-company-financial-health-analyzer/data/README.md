# Data provenance — Day 21 Company Financial Health Analyzer

## Source

- **Primary: U.S. Securities and Exchange Commission, EDGAR company facts
  and submissions APIs (data.sec.gov), accessed 2026-11-28.** No key, no
  sign-up; a `User-Agent` header with a contact address is required.
  Endpoints: `https://www.sec.gov/files/company_tickers.json` (ticker →
  CIK), `https://data.sec.gov/api/xbrl/companyfacts/CIK<cik10>.json`
  (all XBRL facts per company). Annual 10-K facts only, FY2019–FY2026.
- **Macro context: Federal Reserve Bank of St. Louis (FRED),
  `fredgraph.csv`, no key.** Series DGS10 (10-year Treasury yield,
  daily) and BAA (Moody's BAA corporate bond yield, monthly).
- **Terms:** EDGAR data is public U.S. government filing data; FRED
  series are public Federal Reserve data. No licence restricts reuse
  of the reported figures; attribution is given on every surface.

## Fetch outcome

- All 8 live calls returned HTTP 200 on 2026-11-28 (6 companyfacts +
  2 FRED series). No synthetic data anywhere in the build
  (`data_source.json`: `"source": "live"`, `"synthetic": false`).
- 46 company-years: AAPL/MSFT/NVDA/WMT FY2019–FY2026 (8 each),
  AMZN/JNJ FY2019–FY2025 (7 each — their FY2026 10-Ks are not yet
  filed). Latest filings: AAPL 10-K filed 2026-11-03 (period ended
  2026-09-26), NVDA 10-K filed 2026-02-25 (period ended 2026-01-25).

## Row counts and coverage

| File | Rows | Notes |
|---|---|---|
| `data/raw/*_companyfacts.json` (6) | — | Verbatim downloads, 4.2–5.5 MB each (see commit rule below) |
| `data/raw/DGS10.csv` | 16,932 daily obs, 1962 → 2026-11-25 | Committed |
| `data/raw/BAA.csv` | 1,294 monthly obs, 1919 → 2026-10-01 | Committed |
| `data/processed/annual_facts.csv` | 46 company-years | One row per company per fiscal year |
| `data/processed/ratios.csv` | 46 | All ratios in brief §3 |
| `data/processed/zscore.csv` | 46 | Altman Z' components, band, health label |
| `data/processed/company_summary.csv` | 6 | Latest filed year per company |
| `data/processed/macro_annual.csv` | 8 (2019–2026) | Annual averages; 2026 is partial-year |
| `data/processed/summary_stats.csv` | 14 metrics | Headline numbers |
| `data/processed/financial_health.sqlite` | 4 tables | companies / annual_facts / ratios / zscore |

## Per-company tag coverage and gaps (verified from the downloads)

The annual value for a tag is the 10-K fact with the latest fiscal-year
end date (ties break on latest filing date). A missing tag yields an
empty cell (n/a), never a zero-filled ratio.

- **Revenue:** `RevenueFromContractWithCustomerExcludingAssessedTax`,
  fallback `Revenues` (NVIDIA switched to `Revenues` for FY2023–2026).
- **Gross profit:** tagged for AAPL/MSFT/NVDA/JNJ. **Derived** for
  AMZN (`Revenue − CostOfGoodsAndServicesSold`) and WMT
  (`Revenue − CostOfRevenue`) — flagged `gross_profit_derived` in
  `annual_facts.csv`. Derived margins are sane (AMZN 41.0% → 50.3%,
  WMT 24.5% → 24.2% over the window).
- **Operating income:** tagged for AAPL/MSFT/NVDA/AMZN/WMT. **J&J has
  no operating-income tag** in its filings (its consolidated statement
  reports no operating-income line) — J&J operating margin, interest
  coverage and Altman Z' are all n/a.
- **Equity:** `StockholdersEquity`, except J&J which uses
  `StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest`
  (total equity incl. noncontrolling interest). No company needed the
  Assets − Liabilities identity for equity.
- **Total liabilities:** tagged except AMZN/WMT, where
  `Liabilities = Assets − Equity` (accounting identity, flagged
  `liabilities_derived`).
- **Long-term debt:** the **noncurrent portion only**
  (`LongTermDebtNoncurrent`) for every company, so the definition is
  consistent across years — the `LongTermDebt` tag mixes total debt
  (AAPL FY2023: USD 105.1B) with noncurrent-only values in earlier
  years (USD 95.3B). NVIDIA's noncurrent tag starts FY2021, so its
  FY2019–2020 debt-to-equity is n/a.
- **Operating cash flow:** `NetCashProvidedByUsedInOperatingActivities`
  (the naive tag `NetCashProvidedByOperatingActivities` does not exist
  — verified in the probe). Present for all 6 companies, all years.
- **Capital expenditure:** `PaymentsToAcquirePropertyPlantAndEquipment`,
  fallback `PaymentsToAcquireProductiveAssets` (Amazon FY2019–2025,
  NVIDIA FY2024–2026). NVIDIA free cash flow is therefore available
  only from FY2024.
- **Interest expense:** tagged only to FY2023 (AAPL/AMZN/J&J) and
  FY2024 (MSFT/NVDA); filers stopped tagging it in later years.
  Walmart has no interest-expense tag at all. Interest coverage is
  n/a beyond those years.
- **Inventory / receivables / PP&E / retained earnings:** present for
  all 6 companies except Walmart receivables (no tag — receivables are
  not a published ratio input here, so nothing is lost).
- **Macro:** DGS10 annual average 2025 4.29%, 2026 4.56% (partial year,
  to 25 Nov 2026); BAA 2025 6.00%, 2026 6.14% (partial year, to Oct 2026).

## Commit rule for data files

- Small raw data IS committed: the 2 FRED CSVs (~290 KB total) are in
  `data/raw/`.
- **Exception (plan §3):** the 6 verbatim companyfacts JSONs are
  4.2–5.5 MB each (~28 MB total), over the 1 MB-per-file rule, so they
  are `.gitignore`d (`data/raw/*_companyfacts.json`) and regenerated by
  `python -m src.data_pipeline --live`. Their URLs, byte sizes and
  SHA-256 hashes are recorded in the committed
  `data/raw/companyfacts_manifest.json` so any rebuild can be verified.
- The 8 processed files (CSVs + SQLite, ~90 KB total) ARE committed —
  they are the reproducible analysis output.
- Synthetic fallback output (`data/raw/*_synthetic.json`) is never
  committed and never overwrites real raws.

## Manual validation (one metric, by hand)

Apple FY2024 revenue from the committed panel: USD 391,035,000,000 —
matches Apple's reported FY2024 total net sales (USD 391.0B, 10-K filed
Oct 2024). Apple FY2025 revenue USD 416,161,000,000 (reported USD
416.2B). NVIDIA FY2026 revenue growth recomputed by hand:
215,938 / 11,716 − 1 = 17.43x over 7 years; the pipeline's FY2026 YoY
value 0.654735 matches 215,938 / 130,497 − 1 = 0.654735 (FY2025 revenue
USD 130,497m). See `test_report.md` for the full hand-validation.

## Versions used for this build

Python 3.12.3; pandas 3.1.1, numpy 2.5.4, matplotlib 3.11.2, streamlit
1.66.1, requests 2.34.2, pytest 9.2.0, pytest-cov 7.1.0 (see
`requirements.txt`).
