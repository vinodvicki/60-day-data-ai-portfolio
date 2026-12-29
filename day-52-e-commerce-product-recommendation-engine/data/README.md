# Day 52 — Data

## Source and licence

Online Retail II (UCI 502), Chen, D. (2012), DOI
[10.24432/C5CG6D](https://doi.org/10.24432/C5CG6D), **CC BY 4.0** data
licence (code is MIT; the licences are different). Downloaded
2026-12-29 from
`https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip`
(lowercase only), SHA-256 verified: zip
`572e36277c2390fbfde10664750731e0a86f55e33470d91919085f0408e67bfb`
(45,622,418 B), xlsx `online_retail_II.xlsx`
`bcbe73b35f5b7babf197fb0cb983a11f5d9ff929078d4aa53d171b1f2df2e980`
(45,622,278 B). Full provenance in `data_source.json`.

## Cohort restriction (why only part of the workbook)

Only sheet `Year 2009-2010` with `InvoiceDate < 2010-12-01` is used.
The `Year 2010-2011` sheet (541,910 rows) is essentially the same
2010-2011 transactions Days 10-12 used via UCI 352; restricting to the
disjoint 2009-2010 year gives **zero transaction overlap** with those
days. Sheet 2 is never read into the cohort. A test asserts the
committed extract max date is before 2010-12-01 (measured max
2010-11-30 19:35).

## Cleaning funnel

Sheet rows 525,461 -> date cut 502,938 -> exact duplicates dropped
496,394 -> cancellations dropped 486,541 -> Quantity > 0: 484,484 ->
Price > 0: 483,034 -> Customer ID present 386,732 -> product stock
codes only (starts with a digit) **385,427 lines, 4,239 customers,
3,998 items, 18,192 invoices**. Cancellations are excluded, never
negative feedback. Interaction grain: 379,756 distinct
(customer, invoice, stock code) basket lines. (Plan expected 391,850
lines; the 6,423 difference is the exact-duplicate step.)

## Committed files: derived extract, not the raw workbook

The 45.6 MB workbook breaches the portfolio data-size rule and is
gitignored (`data/raw/*.zip`, `data/raw/*.xlsx`). The committed
quarterly `csv.gz` files are a **derived extract** (offline cache),
deterministic gzip (mtime=0, sorted rows):

- `raw/interactions_2009Q4.csv.gz` ... `raw/interactions_2010Q4.csv.gz`
  (5 files, 379,756 rows, 1,393,124 B total). Columns:
  `customer_id,invoice,invoice_date,stock_code`.
- `raw/item_description_counts_2009Q4.csv.gz` ... `..._2010Q4.csv.gz`
  (5 files, 15,388 rows, 180,266 B total). Columns:
  `stock_code,description,line_count` over cleaned lines per quarter —
  this is what makes the catalogue and TF-IDF path rebuildable offline
  with train-window-only modal descriptions.
- `processed/*.csv` — exactly 13 tables (data quality, basket summary,
  split summary, item catalogue, validation tuning, model metrics,
  segment metrics, per-customer test metrics, bootstrap CIs,
  cold-start summary, demo recommendations, related items, model
  meta). No environment-version, runtime or timestamp rows, so the
  offline rebuild is byte-identical.

Total committed `data/` is under the 5 MB/day cap; every file is under
1 MB. Exact per-file rows/bytes are in `data_source.json`.

## Rebuild

```bash
.venv/bin/python src/data_pipeline.py --offline  # from committed extracts, no network
.venv/bin/python src/data_pipeline.py            # re-download, verify SHA-256, regenerate extracts
```

Live fetch regenerates both extract families byte-identically; a hash
mismatch stops the run (never a silent synthetic fallback).
`synthetic: false` in `data_source.json`.
