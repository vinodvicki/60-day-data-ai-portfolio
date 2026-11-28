# Day 21 — Company Financial Health Analyzer

> **60-Day Data Analytics + AI Portfolio, Day 21.**
> Revenue, margins, leverage and liquidity for six large US companies,
> from their reported 10-K filings — plus an evidence-limited
> financial-health classification. Educational analytics prototype —
> **not investment advice**.

## Problem

Six large companies report very different financial shapes: a hardware
maker, two software/cloud businesses, a chip maker, a retailer and a
healthcare company. A single revenue number says nothing about whether
a company is healthy — margins, leverage, liquidity and cash
generation have to be read together, from the filings themselves. This
project answers three questions:

1. How fast has each company's revenue grown since FY2019, and at what
   margins (gross, operating, net)?
2. How leveraged and how liquid is each company — can it cover its
   short-term bills and service its debt from operating profit?
3. Where does each company sit on an evidence-limited financial-health
   classification (Altman Z′ bands) in its latest filed year, and how
   has that moved since FY2019?

## Dataset

- **Source:** U.S. Securities and Exchange Commission, EDGAR company
  facts and submissions APIs (data.sec.gov), accessed 2026-11-28. No
  key; a `User-Agent` header with a contact address is required.
- **Companies:** Apple (AAPL), Microsoft (MSFT), NVIDIA (NVDA),
  Amazon (AMZN), Walmart (WMT), Johnson & Johnson (JNJ) — 46
  company-years, annual 10-K facts only, FY2019 to the latest filed
  year (FY2026 for AAPL/MSFT/NVDA/WMT, FY2025 for AMZN/JNJ — their
  FY2026 10-Ks are not yet filed).
- **Macro context:** FRED `fredgraph.csv`, DGS10 (10-year Treasury)
  and BAA (Moody's BAA corporate bond yield), annual averages.
- **Terms:** public filing data; attribution on every surface. Full
  provenance, per-company tag gaps and the raw-file size decision are
  in [data/README.md](data/README.md).
- **Raw files:** the 6 verbatim EDGAR companyfacts JSONs are 4.2–5.5 MB
  each and are **not** committed (regenerate with
  `python -m src.data_pipeline --live`); their URLs, sizes and SHA-256
  hashes are in `data/raw/companyfacts_manifest.json`. The 2 FRED CSVs
  and all 8 processed files are committed.

## Tools

Python 3.12.3; pandas, numpy, matplotlib, Streamlit, requests (see
[requirements.txt](requirements.txt)). Tests: pytest + pytest-cov,
ruff, black, mypy (strict-by-default). No scikit-learn — this day is
descriptive plus a formula classification (Altman Z′), no trained
model.

## Method

1. **Fetch:** one GET per companyfacts file + one per FRED series,
   sequential, with the EDGAR `User-Agent` header.
2. **Select:** for each us-gaap tag, the 10-K fact with the latest
   fiscal-year-end date per fiscal year (ties break on latest filing
   date). Revenue falls back to `Revenues` where the contract-revenue
   tag stops (NVIDIA FY2023+); gross profit for Amazon/Walmart is
   revenue minus the filer's cost-of-sales tag; total liabilities for
   Amazon/Walmart are Assets minus Equity; long-term debt is the
   noncurrent portion only, for a consistent definition. A missing tag
   yields n/a, never a zero.
3. **Compute:** revenue growth, gross/operating/net margin, ROE, ROA,
   current and quick ratio, debt-to-equity, total leverage, interest
   coverage, operating-cash-flow margin and free cash flow (see
   `src/analysis.py`), plus the Altman Z′ score (book-equity variant)
   and its Safe / Grey zone / Distress zone band.
4. **Store:** the panel is written as CSVs and as a SQLite database
   (`data/processed/financial_health.sqlite`: companies, annual_facts,
   ratios, zscore) — the notebook runs three SQL example queries
   against it.
5. **Validate:** one metric hand-checked (Apple FY2024 revenue USD
   391,035,000,000 matches the reported 10-K figure; NVIDIA FY2026
   YoY growth recomputed exactly — see `test_report.md`).

**Altman Z′ (book-equity variant, Altman 1983):**
Z′ = 0.717·(WorkingCapital/Assets) + 0.847·(RetainedEarnings/Assets) +
3.107·(EBIT/Assets) + 0.420·(Equity/Liabilities) +
0.998·(Revenue/Assets). Bands: Z′ > 2.90 Safe, 1.23–2.90 Grey zone,
< 1.23 Distress zone. Book equity is used (not market value) because
market capitalisation is not in EDGAR filings. The classification
reads reported figures only — it is not a default prediction.

## Key insights

1. **NVIDIA grew 18x; everyone else grew steadily.** NVIDIA revenue
   went from USD 11.7B (FY2019) to USD 215.9B (FY2026), a 51.6% CAGR
   and +65.5% in FY2026 alone. Microsoft grew 14.9% a year, Amazon
   16.9%, Apple 9.1%, Walmart 4.8%, J&J 2.3%. Combined latest-year
   revenue of the six is USD 2,544.1B.
2. **Margins split the group three ways.** Latest year: NVIDIA leads
   every margin (gross 71.1%, operating 60.4%, net 55.6%), Microsoft is
   second (67.9% / 46.8% / 40.3%), Walmart is last by a distance
   (24.2% / 4.2% / 3.1%). Apple (48.8% / 33.0% / 27.6%) and J&J
   (67.9% gross, 28.5% net) sit in the middle; Amazon's net margin is
   10.8% on a 50.3% gross margin.
3. **Leverage is low everywhere; liquidity is thin except NVIDIA.**
   Long-term debt to equity is below 0.7x for all six (Microsoft
   0.07x, NVIDIA 0.05x). Current ratios cluster just above 1.0x
   (Apple 1.02x, J&J 1.03x, Amazon 1.05x, Microsoft 1.23x) — except
   NVIDIA at 3.91x and Walmart at 0.79x, which is normal for a
   retailer that collects cash before paying suppliers.
4. **Classification: two Safe, three Grey, one not classifiable.**
   NVIDIA (Z′ 5.26) and Walmart (3.28) are Safe; Apple (2.59),
   Microsoft (2.06) and Amazon (1.87) are Grey zone; nobody is in the
   Distress zone. J&J has no Z′ — its filings carry no operating-income
   tag. Walmart is Safe on Z′ but only "Watch" as a health label
   because its current ratio is below 1.0x.
5. **Cash tells a second story.** Latest free cash flow: Apple USD
   136.1B, NVIDIA USD 96.7B, Microsoft USD 67.0B, J&J USD 19.7B,
   Walmart USD 14.9B — but Amazon only USD 7.7B in FY2025 after USD
   131.8B of capital expenditure. Interest coverage (last available
   year) is comfortable everywhere it can be measured: NVIDIA 128.3x
   (FY2024), Microsoft 37.3x (FY2024), Apple 29.1x (FY2023), Amazon
   11.6x (FY2023).

**Recommendation (analytical next step — never investment advice):**
watch the next filing season for whether NVIDIA's 55.6% net margin
holds as its revenue base gets bigger, and whether Amazon's free cash
flow recovers after its FY2025 capex surge. The Grey-zone trio (Apple,
Microsoft, Amazon) are not distressed, but their Z′ scores have
further to fall than Walmart's or NVIDIA's if earnings slip.

## Visuals

![Revenue growth — indexed, FY2019 = 100 (log scale)](outputs/charts/01_revenue_growth.png)

![Profitability in the latest filed year — margins (%)](outputs/charts/02_margins.png)

![Leverage and liquidity in the latest filed year](outputs/charts/03_leverage_liquidity.png)

![Altman Z'-score history — financial-health classification](outputs/charts/04_zscore.png)

Dashboard preview:

![Dashboard](screenshots/dashboard.png)

## How to run

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m src.data_pipeline --live      # fetch EDGAR + FRED, build the panel
python -m src.data_pipeline --offline   # rebuild from the cached raws (no network)
python -m src.make_charts               # regenerate the 4 charts
streamlit run src/app.py                # dashboard (default port 8501; use 8502+ for smoke tests)
pytest tests/ -q --cov=src --cov-fail-under=30
```

Tests: 35 passed, coverage 75.47% (threshold 30), black + ruff clean,
`mypy src tests` clean, orchestrator validate 11/11, notebook executes
with 0 error cells (19 cells).

## Limitations

- Fiscal years end in different months (Apple September, Microsoft
  June, NVIDIA/Walmart January, Amazon/J&J December) — compare FY to
  FY, not calendar to calendar. Cross-company "latest year" mixes
  FY2025 (AMZN/JNJ) with FY2026 (the rest).
- Ratios use year-end balance-sheet values, not averages; ROE/ROA are
  year-end measures.
- Gross profit for AMZN/WMT is derived from the filer's cost-of-sales
  tag; liabilities for AMZN/WMT are Assets minus Equity; long-term
  debt is the noncurrent portion only.
- J&J has no operating margin, interest coverage or Z′ (no
  operating-income tag in its filings). Interest coverage ends
  FY2023 (FY2024 for Microsoft/NVIDIA) — filers stopped tagging
  interest expense. NVIDIA free cash flow starts FY2024.
- Z′ is a formula classification from reported figures, not a default
  prediction. Nothing here is investment advice.
- Macro averages for 2026 are partial-year (DGS10 to 25 Nov 2026, BAA
  to Oct 2026).

## License

MIT — see [LICENSE](LICENSE). Copyright (c) 2026 Victor.
