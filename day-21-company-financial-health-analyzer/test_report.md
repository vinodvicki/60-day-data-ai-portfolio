# Test report — Day 21 Company Financial Health Analyzer

**Tester, 2026-11-28. Independent re-verification in the coder's venv
(no reinstall, no code edits). Verdict: PASS — no defects, no
send-back to the coder.**

## Gates

| Gate | Result |
|---|---|
| `py_compile` src + tests | PASS |
| `pytest` from the day folder | **35 passed**, coverage **75.47%** (threshold 30) |
| `pytest` from the repo root | **35 passed**, coverage **75.47%** (identical) |
| `black --check src tests` | PASS |
| `ruff check src tests` | PASS |
| `mypy src tests` | PASS (10 source files, no issues) |
| Pipeline `--offline` re-run | PASS — all 7 processed files byte-identical (md5), `data_source.json` byte-identical, still source "live" |
| Notebook (copy without `data/raw/`) | nbconvert, 19 cells, **0 error cells** |
| Streamlit smoke (port 8503) | HTTP 200 on `/` and `/_stcore/health`; real screenshot 1280×4814, 587,797 bytes, md5 efa6403e… — **byte-identical to the coder's port-8502 capture**; port verified free after kill |
| Chart legibility | All 4 PNGs + the dashboard screenshot viewed — PASS (see notes) |
| Hand-validation (from the raw EDGAR JSONs, not the processed CSVs) | AAPL FY2024 revenue diff **0.0**; NVDA FY2026 YoY growth diff **0.0**; NVDA FY2026 Z′ recomputed from raw facts diff **0.0** |

## Hand-validation (exact numbers)

Recomputed directly from the verbatim `data/raw/*_companyfacts.json`
downloads, independently of the pipeline output:

- AAPL FY2024 revenue: USD 391,035,000,000 from the raw JSON — matches
  Apple's reported FY2024 total net sales exactly (diff 0.0).
- NVDA FY2026 YoY revenue growth: 215,938 / 130,497 − 1 = 0.6547353579
  from the raw `Revenues` facts — matches the stored ratio exactly
  (diff 0.0).
- NVDA FY2026 Altman Z′ recomputed from the seven raw input facts
  (working capital, retained earnings, EBIT, equity, liabilities,
  revenue, assets): 5.261276 — matches the stored Z′ exactly
  (diff 0.0).

## Chart / dashboard notes

- Chart 01 footer now reads "NVIDIA FY2019 revenue USD 11.7B to
  FY2026 USD 215.9B." — the coder's mathtext fix is confirmed on the
  regenerated PNG.
- Chart 02: J&J operating margin correctly shows "n/a"; AMZN/WMT
  gross margins are the derived values (50.3% / 24.2%).
- Chart 03: AAPL debt-to-equity 0.61x uses the noncurrent-portion
  definition (see data/README.md); Walmart current ratio 0.79x sits
  below the 1.0x line as documented.
- Chart 04: band shading + 2.90/1.23 lines legible; J&J correctly
  absent (no Z′).
- Dashboard screenshot (port 8503): KPI row reads 478.8 / 27.6% /
  1.02 / "Grey zone (2.59)"; ratio history shows percentages with
  "n/a" where a tag is missing; all 4 charts render; assumptions and
  attribution sections complete. No rendering errors in the server log.

## Defects

**None.** No send-back to the coder. The two defects the coder fixed
in-stage (app KPI money/Z′ truncation, chart-01 mathtext footer) are
both verified fixed on the regenerated artifacts.

## Known limitations (documented, not defects)

- The 6 verbatim companyfacts JSONs (28.2 MB) are git-ignored per
  plan §3; the two raw-dependent tests skip when they are absent, and
  the offline rebuild is covered by a fixture-tree test.
- Interest coverage ends FY2023/FY2024; J&J has no Z′; NVIDIA free
  cash flow starts FY2024 — all disclosed in README/data/README.md.

## Next role's first step (optimizer)

Re-run `pytest` + `mypy` after any change; verify every published
number in README/insights against the committed CSVs; do not re-run a
live fetch — the data is verified.
