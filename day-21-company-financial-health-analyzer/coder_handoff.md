# Coder handoff — Day 21 Company Financial Health Analyzer

## What was produced

- `src/analysis.py` — pure ratio/classification functions (revenue
  growth, margins, ROE/ROA, current/quick ratio, debt-to-equity, total
  leverage, interest coverage, OCF margin, FCF, Altman Z′ + bands +
  health label, CAGR). Every ratio returns `None` on a missing input.
- `src/data_pipeline.py` — EDGAR companyfacts fetch (6 companies, no
  key, proper User-Agent) + FRED DGS10/BAA; annual 10-K fiscal-year-end
  selection; all ratios + Z′; the 8 frozen processed files (incl.
  `financial_health.sqlite`); `--live | --offline | --use-cache |
  --synthetic`. Offline runs do not clobber a live `data_source.json`.
- `src/make_charts.py` — 4 charts from processed CSVs only, 1280 px.
- `src/app.py` — Streamlit dashboard (processed CSVs + charts only;
  company selector, KPI row, formatted ratio/Z′ tables, 4 charts,
  macro table, 7 labelled assumptions, not-investment-advice notice).
- `notebooks/analysis.ipynb` — 19 cells, reads processed CSVs + SQLite
  only, 3 SQL example queries, `_find_root()` from the notebook
  location, hand-validation cell.
- `tests/` — conftest.py (sys.path bootstrap), test_analysis.py (11),
  test_pipeline.py (16), test_make_charts.py (2), test_smoke.py (6).
- `data/raw/` — 6 verbatim companyfacts JSONs (4.2–5.5 MB each,
  git-ignored per plan §3) + `companyfacts_manifest.json` (URLs, bytes,
  SHA-256) + 2 committed FRED CSVs. `data/processed/` — the frozen 8
  files. `data/README.md`, `outputs/insights_summary.md`, `README.md`
  (4 charts embedded + dashboard preview), `requirements.txt` (pinned).
- `research_brief.md` §7 + `plan.md` §3 — coder corrections to the
  researcher's probe (tag presence ≠ FY coverage; see below).

## Verified numbers (coder's gates, all in the day venv)

- `black --check src tests` PASS; `ruff check src tests` PASS;
  `mypy src tests` PASS (10 source files, no issues).
- `pytest tests/ -q --cov=src --cov-fail-under=30`: **35 passed**,
  coverage **75.47%** (threshold 30).
- Notebook: nbconvert execute, 19 cells, **0 errors** (executed to a
  /tmp copy; the committed notebook is unexecuted, per Days 19–20).
- Pipeline: `--live` 2026-11-28T14:21:00Z, 46 company-years, 6
  companies, `data_source.json` source "live", synthetic False.
  `--offline` rebuild reproduces the processed CSVs byte-identically
  and leaves a live `data_source.json` untouched (test-asserted).
- Streamlit smoke (port 8502): HTTP 200 on `/` and `/_stcore/health`;
  real screenshot `screenshots/dashboard.png` 1280×4814, 587,797 bytes,
  md5 efa6403e05ba9d97f0c0858c9c785b60; port verified free after kill.
- Headline findings: NVDA revenue USD 11.7B → USD 215.9B (51.6% CAGR,
  +65.5% FY2026); NVDA net margin 55.6%, MSFT 40.3%, WMT 3.1%;
  combined latest revenue USD 2,544.1B; Z′ NVDA 5.26 Safe, WMT 3.28
  Safe, AAPL 2.59 / MSFT 2.06 / AMZN 1.87 Grey zone, JNJ not available;
  FCF AAPL USD 136.1B, NVDA USD 96.7B, AMZN USD 7.7B.

## Known gaps / defects fixed in-stage

- **D-1 (data, real):** the researcher's probe checked tag presence,
  not FY coverage. The downloads showed: J&J has no operating-income
  tag (Z′ n/a); AMZN/WMT have no `GrossProfit` tag (derived from
  cost-of-sales tags — margins sane: AMZN 41.0% → 50.3%, WMT
  24.5% → 24.2%); `LongTermDebt` mixes definitions (fixed by using
  the noncurrent portion for all six); interest expense ends
  FY2023/FY2024; NVIDIA capex only from FY2024 (ProductiveAssets
  fallback); Walmart inventory IS present (brief corrected). All
  recorded in brief §7, plan §3, data/README.md.
- **D-2 (data):** FRED `fredgraph.csv` header is
  `observation_date,<SERIES>`, not `DATE,VALUE` — the parser now uses
  positional columns.
- **D-3 (charts):** matplotlib mathtext mangled the chart-01 footer
  (`$11.7B … $215.9B`) — dollars rewritten as "USD …".
- **D-4 (app, real — caught by the screenshot):** the Revenue KPI
  showed "478834000.0" (`_money` divided by 1,000 instead of 1e9) and
  the Z′ KPI was truncated ("Grey zone (Z' = …"). Fixed: divide by
  1e9, short "Grey zone (2.59)" value; ratio tables now show
  percentages with n/a instead of raw decimals and "None".
- **D-5 (data):** pandas reads bare "n/a" back from CSV as NaN, so
  the Z′ missing label is the words "not available".
- Raw companyfacts JSONs (28.2 MB total) are git-ignored per plan §3;
  the manifest + processed files are committed. Tests that need the
  raws skip when they are absent; the offline rebuild is tested on a
  small fixture tree.

## Next role's first step (tester)

Re-run every gate independently in the coder's venv (do not reinstall):
`py_compile`, `pytest` from the day folder AND the repo root, the
notebook from a copy, the pipeline `--offline`, a fresh-port smoke
test (8503+) with your own screenshot, and hand-validate one metric
from the committed CSVs (suggested: AAPL FY2024 revenue USD
391,035,000,000 or the NVIDIA FY2026 YoY growth 0.654735). Do not edit
code to make a test pass — report defects with exact numbers.
