# Day 21 — Research Brief: Company Financial Health Analyzer

**Roadmap entry (Day 21, Banking, Finance & Economics):** "Extract reported
income, balance sheet, and cash flow figures to compare revenue, margins,
leverage, and liquidity." **Deliverable:** Financial ratio dashboard and
company brief. **Core skills:** Classification, financial ratios, SQL,
macroeconomic visualization. **Suggested data:** FRED, SEC EDGAR, public
fraud benchmark datasets.

**Date verified:** 2026-11-28 (one lean probe pass, three rounds — the probe
scripts are kept at `~/workspace/day-21-probe/probe.py`,
`probe2.py`, `probe3.py`; no live fetch by the researcher — the coder
fetches).

## 1. Data source (verified from scratch)

**Primary source: SEC EDGAR company facts + submissions APIs — no key, no
sign-up, but EDGAR requires a proper `User-Agent` header with a contact
address.** Probe used
`User-Agent: Muse-Research thulluruvinodkumar@gmail.com`; all calls
returned HTTP 200. Be polite: sequential requests, ≥0.5 s spacing, one
retry after 30 s on 5xx. EDGAR fair-access guidance caps at 10 requests
per second — the build stays far below that (8 calls total: 1 ticker
lookup + 6 companyfacts + 2 FRED series).

Endpoints (verified):

```
https://www.sec.gov/files/company_tickers.json        # ticker -> CIK
https://data.sec.gov/submissions/CIK<cik10>.json      # filing index, 10-K dates
https://data.sec.gov/api/xbrl/companyfacts/CIK<cik10>.json  # all XBRL facts
```

Response: JSON. `companyfacts` returns `facts["us-gaap"][TAG]["units"]["USD"]`
— a list of dated values; filter to `form == "10-K"` and take the
fiscal-year-end value per fiscal year (`fy`). Annual figures only
(10-K); quarterly values are NOT used.

### 1a. Companies (6, non-financial — see §1b for the two rejections)

| Ticker | Company | CIK | Fiscal year ends | Latest 10-K |
|---|---|---|---|---|
| AAPL | Apple Inc. | 0000320193 | September | filed 2026-11-03, period 2026-09-26 (FY2026) |
| MSFT | Microsoft Corp | 0000789019 | June | FY2026 (10-K facts to FY2026) |
| NVDA | NVIDIA Corp | 0001045810 | January | filed 2026-02-25, period 2026-01-25 (FY2026) |
| AMZN | Amazon.com, Inc. | 0001018724 | December | FY2025 (10-K facts to FY2025) |
| WMT | Walmart Inc. | 0000104169 | January | FY2026 (10-K facts to FY2026) |
| JNJ | Johnson & Johnson | 0000200406 | December | FY2025 (10-K facts to FY2025) |

**Analysis window: FY2019–FY2026 (8 fiscal years).** Fiscal years end in
different calendar months (Sep/Jun/Jan/Dec) — the panel is labelled by
fiscal year, never aligned to calendar year, and the dashboard must say
so. AMZN/JNJ latest filed year is FY2025; their FY2026 10-Ks are not yet
filed (AMZN files ~Feb 2027, JNJ ~Feb 2027).

### 1b. Rejected companies (evidence, not preference)

- **JPM (JPMorgan Chase, CIK 0000019617):** a bank — its facts lack
  `RevenueFromContractWithCustomerExcludingAssessedTax`, `GrossProfit`,
  `OperatingIncomeLoss`, `AssetsCurrent`, `LiabilitiesCurrent`,
  `InventoryNet`, `AccountsReceivableNetCurrent`. Banks report interest
  income, deposits and loans, not the income-statement/balance-sheet
  shape this day's ratios need. Current ratio / gross margin are
  meaningless for a bank. Excluded.
- **XOM (Exxon Mobil, ticker file CIK 0002115436):** resolves to
  "ExxonMobil Holdings Corporation", a holdings entity whose facts have
  no 10-K `Revenues` at all. The operating company's CIK (0000034088)
  was not verified in this probe pass. Excluded rather than guessed.

### 1c. Tag map (verified per company — coder uses this, never re-searches)

Primary revenue tag is `RevenueFromContractWithCustomerExcludingAssessedTax`;
fallback `Revenues` (NVDA switched to `Revenues` for FY2023–FY2026 — the
contract tag stops at FY2022 for NVDA; WMT has both).

| Fact | us-gaap tag | Present for |
|---|---|---|
| Revenue | `RevenueFromContractWithCustomerExcludingAssessedTax`, fallback `Revenues` | all 6 |
| Net income | `NetIncomeLoss` | all 6 |
| Gross profit | `GrossProfit` | AAPL, MSFT, NVDA, JNJ tagged; **AMZN/WMT derived** (revenue minus the filer's cost-of-sales tag — see §7) |
| Operating income (EBIT proxy) | `OperatingIncomeLoss` | AAPL, MSFT, NVDA, AMZN, WMT — **missing for JNJ** (only FY2011–2014; see §7) |
| Total assets | `Assets` | all 6 |
| Current assets | `AssetsCurrent` | all 6 |
| Current liabilities | `LiabilitiesCurrent` | all 6 |
| Total liabilities | `Liabilities` | AAPL, MSFT, NVDA, JNJ — **missing for WMT, AMZN**; fallback `Liabilities = Assets − StockholdersEquity` (accounting identity, labelled in code) |
| Equity | `StockholdersEquity` | AAPL, MSFT, NVDA, AMZN, WMT; **JNJ via `StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest`** (see §7) |
| Long-term debt | `LongTermDebtNoncurrent` (noncurrent portion only) | all 6 (NVDA from FY2021; see §7) |
| Cash | `CashAndCashEquivalentsAtCarryingValue` | all 6 |
| Operating cash flow | `NetCashProvidedByUsedInOperatingActivities` | all 6, all years (verified from the downloads) |
| Interest expense | `InterestExpense` | to FY2023 (AAPL/AMZN/JNJ) / FY2024 (MSFT/NVDA); **missing for WMT** and in later years (see §7) |
| Inventory | `InventoryNet` | all 6 (Walmart's is present — the probe note saying otherwise was wrong; see §7) |
| Receivables | `AccountsReceivableNetCurrent` | AAPL, MSFT, NVDA, AMZN, JNJ — **missing for WMT** |
| PP&E | `PropertyPlantAndEquipmentNet` | all 6 |
| Retained earnings | `RetainedEarningsAccumulatedDeficit` | **NOT probed** — coder verifies presence per company; if absent, Altman Z′ is n/a for that company |

**Trap found by the probe (do not repeat the naive tag):** the operating
cash-flow tag is `NetCashProvidedByUsedInOperatingActivities`, NOT
`NetCashProvidedByOperatingActivities` (that tag does not exist for AAPL
or MSFT — both return MISSING). Same pattern for investing/financing.

**Selection rule for the annual value:** among 10-K facts for a tag and
fiscal year, take the fact whose `end` date is the fiscal year end
(latest `end`); if several share the end date, take the one with the
latest `filed` date. Values are in USD as reported (no scaling — EDGAR
facts carry the reported magnitude; verify a known value in the
hand-validation step, e.g. AAPL FY2025 revenue ≈ $391.0B).

## 2. Macro context (verified, FRED `fredgraph.csv` — no key)

| Series | What it is | Latest (probe) | Use |
|---|---|---|---|
| DGS10 | 10-Year Treasury Constant Maturity Rate, daily | 2026-11-25, 4.85% | annual average, borrowing-cost context |
| BAA | Moody's BAA Corporate Bond Yield, monthly | 2026-10-01, 6.59% | annual average, credit-spread context |

Both HTTP 200 on 2026-11-28. One GET per series, sequential. These are
context only — no company ratio depends on them.

**Not used:** public fraud benchmark datasets (roadmap lists them as a
suggestion; this day is a ratio/health analysis of reported filings, not
a fraud detector — no fraud dataset is fetched and no fraud claim is
made). BLS/FRED CPI is not needed — Day 20 already covered inflation.

## 3. Metric definitions (frozen — later roles copy these, never redefine)

All ratios are computed from the annual 10-K panel (USD millions as
reported). A ratio is n/a (not zero) when an input tag is missing.

- **Revenue growth (YoY)** = `Revenue(t) / Revenue(t-1) − 1`.
- **Gross margin** = `GrossProfit / Revenue`.
- **Operating margin** = `OperatingIncomeLoss / Revenue`.
- **Net margin** = `NetIncomeLoss / Revenue`.
- **ROE** = `NetIncomeLoss / StockholdersEquity` (year-end equity).
- **ROA** = `NetIncomeLoss / Assets` (year-end assets).
- **Current ratio** = `AssetsCurrent / LiabilitiesCurrent`.
- **Quick ratio** = `(AssetsCurrent − InventoryNet) / LiabilitiesCurrent`
  (if inventory were absent for a filer, the quick ratio would fall back
  to the current ratio and be flagged — no filer needs this in the event;
  see §7).
- **Debt-to-equity** = `LongTermDebt / StockholdersEquity`.
- **Total leverage** = `Liabilities / Assets` (Liabilities via the
  identity fallback where the tag is absent).
- **Interest coverage** = `OperatingIncomeLoss / InterestExpense`
  (n/a for WMT).
- **Operating cash-flow margin** = `OperatingCashFlow / Revenue`.
- **Free cash flow** = `OperatingCashFlow − CapitalExpenditure`
  (CapEx tag `PaymentsToAcquirePropertyPlantAndEquipment` — coder
  verifies; if absent, FCF is n/a, not estimated).
- **Altman Z′-score (book-equity variant, Altman 1983, for non-financial
  firms)** = `0.717·(WorkingCapital/Assets) + 0.847·(RetainedEarnings/Assets)
  + 3.107·(EBIT/Assets) + 0.420·(Equity/Liabilities) + 0.998·(Revenue/Assets)`,
  where WorkingCapital = AssetsCurrent − LiabilitiesCurrent and
  EBIT = OperatingIncomeLoss. Bands: **Z′ > 2.90 Safe, 1.23–2.90 Grey
  zone, < 1.23 Distress zone**. Labelled on every surface as an
  evidence-limited classification from reported figures only — it is
  NOT a default prediction, NOT investment advice, and it uses book
  equity (not market value) because market capitalisation is not in
  EDGAR filings. The original market-value Z-score is NOT computed.
- **Classification** (roadmap "Classification" skill) = the Z′ band
  above, per company per fiscal year, plus a one-line plain-language
  health label (Strong / Watch / Strained) derived ONLY from the band
  and the liquidity/leverage ratios — no other model is built.

## 4. SQL (roadmap core skill)

The pipeline writes a SQLite database `data/processed/financial_health.sqlite`
with tables `companies`, `annual_facts`, `ratios`, `zscore` — built from
the same panel the CSVs carry. The notebook runs at least three example
queries (top margins, leverage ranking, Z′ history). SQL is a delivery
mechanism for the panel, not a separate data source.

## 5. Assumptions to label on the dashboard

1. Annual figures only, from 10-K filings via SEC EDGAR; fiscal years
   end in different months — compare FY to FY, not calendar to calendar.
2. Ratios use year-end balance-sheet values (not averages) — disclosed
   on the dashboard; ROE/ROA are therefore year-end, not average-balance.
3. Liabilities for WMT/AMZN are derived as Assets − Equity (identity),
   labelled wherever shown.
4. Z′ is the book-equity variant with the bands above; it classifies
   reported-figure health only and is not a default prediction or
   investment advice.
5. Macro series (DGS10, BAA) are context only.
6. No forecast is made — this day is descriptive + classification of
   reported history.

## 6. Fallback parameters (if the live fetch fails)

- Synthetic fallback (labelled `*_synthetic.json`, never overwriting
  real files): 6 fictional companies with plausible FY2019–FY2026
  revenue/net-income/balance-sheet series generated from a fixed seed
  (42) — revenue growth 5%/yr ± noise, margins 10–25%, current ratio
  1.0–2.5, debt/equity 0.2–1.5. The fallback exists only so `--offline`
  runs; the real fetch is expected to succeed (EDGAR returned HTTP 200
  for every probe call).
- `--offline` replays from the committed cache (`data/raw/*.json`) with
  no network and must NOT clobber `data_source.json`'s live
  source/quota fields (Days 2/6 lesson).

## 7. Coder corrections (2026-11-28 — verified against the downloaded files)

The probe checked tag *presence*, not FY2019–2026 *coverage*. The
downloaded companyfacts files showed these gaps, and the pipeline
implements the fixes (see `data/README.md` for the full record):

- **Walmart inventory is PRESENT** (`InventoryNet` FY2019–2026) — the
  brief's §1c row saying it was missing was wrong; the quick ratio is
  measured for Walmart (0.24x in FY2026), not set equal to the current
  ratio. Walmart is still missing GrossProfit, Liabilities,
  AccountsReceivableNetCurrent and InterestExpense.
- **Amazon gross profit is DERIVED** (`Revenue −
  CostOfGoodsAndServicesSold`, 41.0% → 50.3%); **Walmart gross profit
  is DERIVED** (`Revenue − CostOfRevenue`, 24.5% → 24.2%). Neither
  filer tags `GrossProfit` in the window.
- **J&J has no operating-income tag** (`OperatingIncomeLoss` only
  FY2011–2014) — J&J operating margin, interest coverage and Altman Z′
  are n/a. J&J equity uses
  `StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest`
  (its plain `StockholdersEquity` tag has no FY values).
- **Long-term debt is the noncurrent portion only**
  (`LongTermDebtNoncurrent`) for all six — the `LongTermDebt` tag mixes
  definitions (AAPL FY2023: USD 105.1B total vs USD 95.3B noncurrent)
  and is missing for AAPL FY2015–2022. NVIDIA's noncurrent tag starts
  FY2021 (FY2019–2020 debt-to-equity n/a).
- **Interest expense ends FY2023** (AAPL/AMZN/JNJ) and **FY2024**
  (MSFT/NVDA) — filers stopped tagging it; Walmart has no tag at all.
- **CapEx fallback:** `PaymentsToAcquireProductiveAssets` (Amazon
  FY2019–2025, NVIDIA FY2024–2026); NVIDIA free cash flow starts
  FY2024.
- **FRED header is `observation_date,<SERIES>`**, not `DATE,VALUE` —
  the pipeline parses columns positionally.
- **Z′ missing label is the words "not available"**, not "n/a" —
  pandas reads bare "n/a" back from CSV as NaN.

## 8. Attribution (copy verbatim into data/README.md and README.md)

"Source: U.S. Securities and Exchange Commission, EDGAR company facts
and submissions APIs (data.sec.gov), accessed 2026-11-28. Macro series:
Federal Reserve Bank of St. Louis (FRED), DGS10 and BAA. Company
financials are as reported in 10-K filings; see data/README.md for
per-company tag coverage and gaps."
