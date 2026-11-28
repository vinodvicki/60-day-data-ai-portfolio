# Checkpoint — Stage 1 Researcher (Day 21)

- **Stage:** researcher — DONE 2026-11-28.
- **Produced:** `research_brief.md` (verified sources, endpoints, tag map,
  metric definitions, fallback parameters).
- **Verified numbers:** EDGAR company_tickers.json HTTP 200; submissions +
  companyfacts HTTP 200 for AAPL/MSFT (round 1), NVDA/JPM/WMT/XOM (round 2,
  JPM/XOM rejected with evidence), NVDA/WMT/XOM/AMZN/JNJ (round 3);
  FRED DGS10 HTTP 200 (latest 2026-11-25, 4.85%) and BAA HTTP 200 (latest
  2026-10-01, 6.59%). Probe scripts kept at `~/workspace/day-21-probe/`.
- **Key findings passed on:** 6 companies (AAPL, MSFT, NVDA, AMZN, WMT, JNJ),
  CIKs in brief §1a; cash-flow tag is
  `NetCashProvidedByUsedInOperatingActivities` (the naive tag does not
  exist); NVDA revenue switches to `Revenues` FY2023+; JPM/XOM excluded
  with evidence; WMT missing GrossProfit/InterestExpense/Inventory/
  Receivables, WMT+AMZN missing `Liabilities` (identity fallback).
- **Gate:** one lean probe pass only; no live fetch by the researcher.
- **Next role's first step (planner):** read `research_brief.md` and write
  `plan.md` with the exact file tree and the frozen processed-file list.
