# Day 21 — Company Financial Health Analyzer: Insights

**Scope:** six large US companies (AAPL, MSFT, NVDA, AMZN, WMT, JNJ),
annual 10-K facts, FY2019 to the latest filed year (FY2026 except
AMZN/JNJ at FY2025). All figures are from the companies' own reported
filings via SEC EDGAR; the full numbers are in
`data/processed/company_summary.csv`, `ratios.csv` and `zscore.csv`.
Educational analytics prototype — **not investment advice**.

## Company briefs (latest filed year)

- **Apple (AAPL, FY2026):** revenue USD 478.8B (+15.1% YoY, 9.1%
  CAGR since FY2019); net margin 27.6%, operating margin 33.0%,
  gross margin 48.8%; current ratio 1.02x; long-term debt/equity
  0.61x; free cash flow USD 136.1B; Altman Z′ 2.59 — **Grey zone,
  Watch**. Most notable move since FY2019: revenue up 84% while the
  Z′ score climbed from 1.74 to 2.59.
- **Microsoft (MSFT, FY2026):** revenue USD 331.8B (+17.8% YoY,
  14.9% CAGR); net margin 40.3%, operating margin 46.8%, gross margin
  67.9%; current ratio 1.23x; long-term debt/equity 0.07x; free cash
  flow USD 67.0B; Z′ 2.06 — **Grey zone, Watch**. Most notable move:
  the steadiest Z′ climb in the group, 1.47 (FY2019) to 2.06, with
  almost no long-term debt.
- **NVIDIA (NVDA, FY2026):** revenue USD 215.9B (+65.5% YoY, 51.6%
  CAGR); net margin 55.6%, operating margin 60.4%, gross margin
  71.1%; current ratio 3.91x; long-term debt/equity 0.05x; free cash
  flow USD 96.7B; Z′ 5.26 — **Safe, Strong**. Most notable move:
  revenue 18.4x since FY2019, Z′ from 1.96 (FY2023) to 5.26.
- **Amazon (AMZN, FY2025):** revenue USD 716.9B (+12.4% YoY, 16.9%
  CAGR); net margin 10.8%, operating margin 11.2%, gross margin
  50.3% (derived); current ratio 1.05x; long-term debt/equity 0.16x;
  free cash flow USD 7.7B after USD 131.8B capex; Z′ 1.87 —
  **Grey zone, Watch**. Most notable move: gross margin up from
  41.0% (FY2019) to 50.3% while capex rose 2.5x in two years
  (USD 52.7B in FY2023 to USD 131.8B in FY2025).
- **Walmart (WMT, FY2026):** revenue USD 706.4B (+4.7% YoY, 4.8%
  CAGR); net margin 3.1%, operating margin 4.2%, gross margin 24.2%
  (derived); current ratio 0.79x, quick ratio 0.24x; long-term
  debt/equity 0.35x; free cash flow USD 14.9B; Z′ 3.28 — **Safe,
  Watch** (Safe band, but current ratio below 1.0x). Most notable
  move: Z′ has stayed Safe every year since FY2019 (2.91–3.43) on the
  thinnest margins in the group.
- **Johnson & Johnson (JNJ, FY2025):** revenue USD 94.2B (+6.0% YoY,
  2.3% CAGR); net margin 28.5%, gross margin 67.9%; current ratio
  1.03x; long-term debt/equity 0.48x; free cash flow USD 19.7B;
  Altman Z′ **not available** — its filings carry no operating-income
  tag. Most notable move: the slowest grower in the group, with the
  second-highest net margin.

## Finding 1 — NVIDIA grew 18x; everyone else grew steadily

NVIDIA revenue went from USD 11.7B (FY2019) to USD 215.9B (FY2026).
The rest compounded at 2–17% a year. Combined latest-year revenue of
the six is USD 2,544.1B. See chart 01.

## Finding 2 — margins split the group three ways

NVIDIA leads every margin (gross 71.1%, operating 60.4%, net 55.6%),
Microsoft is second (67.9% / 46.8% / 40.3%), Walmart is last by a
distance (24.2% / 4.2% / 3.1%). Apple (48.8% / 33.0% / 27.6%) and J&J
(67.9% gross, 28.5% net) sit in the middle. See chart 02.

## Finding 3 — leverage is low everywhere; liquidity is thin except NVIDIA

Long-term debt to equity is below 0.7x for all six in the latest year.
Current ratios cluster just above 1.0x, except NVIDIA (3.91x) and
Walmart (0.79x — normal for a retailer that collects cash before
paying suppliers). Interest coverage, where measurable, is comfortable:
NVIDIA 128.3x (FY2024), Microsoft 37.3x (FY2024), Apple 29.1x
(FY2023), Amazon 11.6x (FY2023). See chart 03.

## Finding 4 — classification: two Safe, three Grey, one not classifiable

Altman Z′ (book-equity variant) puts NVIDIA (5.26) and Walmart (3.28)
in the Safe band and Apple (2.59), Microsoft (2.06) and Amazon (1.87)
in the Grey zone; nobody is in the Distress zone. J&J has no Z′.
Walmart's Z′ has been Safe in all eight years; NVIDIA's crossed into
Safe in FY2024 (4.03) after sitting Grey in FY2021–2023. See chart 04.

## Recommendation (analytical next step — never investment advice)

Watch the next filing season for whether NVIDIA's 55.6% net margin
holds as its revenue base gets bigger, and whether Amazon's free cash
flow recovers after its FY2025 capex surge (USD 131.8B of purchases of
property and equipment against USD 139.5B of operating cash flow). The
Grey-zone trio (Apple, Microsoft, Amazon) are not distressed, but
their Z′ scores have further to fall than Walmart's or NVIDIA's if
earnings slip.

## Limitations

Fiscal years end in different months; "latest year" mixes FY2025
(AMZN/JNJ) with FY2026. Ratios use year-end balance-sheet values.
AMZN/WMT gross profit is derived; AMZN/WMT liabilities are Assets
minus Equity; long-term debt is the noncurrent portion only. J&J has
no operating margin, interest coverage or Z′. Interest coverage ends
FY2023/FY2024. NVIDIA free cash flow starts FY2024. Z′ is a formula
classification from reported figures, not a default prediction.
