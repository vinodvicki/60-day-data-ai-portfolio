# Day 37 — Checkpoint Stage 4: Tester

**Date:** 2026-12-14. **Role:** tester only — verify, do not edit
code/docs. Full detail in `test_report.md`.

## 1. What was produced

- `test_report.md` — verdict, every gate with exact numbers, defects.
- `checkpoint-stage4-tester.md` — this file.
- `screenshots/dashboard.png` — **recaptured by tester** (required
  gate): **211,100 B, md5 `3bc8f3d9d9819b641a7015fdc6cd0d7a`**,
  superseding the coder's 190,071 B / md5 `349e386c…bd49bb`.
  Real full-page capture of the running app on port 8503 via
  Playwright + cached `chromium_headless_shell-1248`
  `executable_path`, waited for KPI text and tile-map image.
- Nothing else written (gate caches `.coverage`/`.mypy_cache/` etc.
  are git-ignored by-products for the optimizer to clean).

## 2. Verified numbers (coder's `.venv`, Python 3.12.3, nothing installed)

- Tree: 49 files excl. venv/caches = coder claim (54 − 5 later-role).
- `py_compile` exit 0; `black --check` clean (15 files);
  `ruff check` clean; `mypy src tests` from day folder clean
  (15 source files).
- `pytest --cov=src --cov-fail-under=30`: **30 passed, coverage
  82.24%** (app.py 100%, data_pipeline.py 61% is the uncovered share).
- Offline rebuild `--offline` exit 0: all 7 processed CSVs
  **byte-identical**, `data_source.json` untouched (hash diff empty).
- Notebook nbconvert exit 0, 15 cells, 0 error cells; copy from
  `/tmp` fails with clear `FileNotFoundError` (correct).
- Orchestrator validate from portfolio root: **11/11**, twice
  (before/after screenshot recapture), no exemption.
- `data/` = 1,383,751 B, largest file 509,595 B, all < 1 MB;
  13 downloads absent + exact-path gitignored (checked one by one);
  all README frozen references exist; no placeholders.
- Hand validation (Texas 2023, different from coder's CA 2025, from
  raw extracts): ZHVI annual mean $306,464.99, income $75,780,
  rent $1,413 → PTI **4.044141**, rent-to-income **22.375297%**,
  state price-to-rent **18.074133** — all **diff 0.000000 at 6 dp**
  vs panel.
- Headlines spot-checked exact: median PTI 4.101947→4.10, HI
  7.889892→7.89, WV 2.800515→2.80; rent median 19.889035%→19.89%
  (2021: 18.73%), FL 27.697103%→27.70%; growth ZHVI +16.54% /
  income +22.84% / rent +34.65% (median-state levels), PTI rose
  29/51; FHFA−ZHVI median gap +6.471546 pp→+6.47, VT +18.42,
  CA −2.46; metro PTR 2026-10 U.S. 15.866581→15.87, SF 27.29,
  Chicago 13.96, U.S. +14.28% since 2015-01. No mismatch anywhere.
- Smoke: fresh port **8503**, HTTP 200 on `/` and `/_stcore/health`
  (`ok`), KPIs 4.10 years / 19.9% / HI 7.9 / WV 2.8 / 15.9 + tile map
  visible in screenshot, server killed, **port 8503 verified free**.
  Log traceback is only the known sandbox inotify watch-limit
  OSError (watcher), no app exception.
- All 5 charts viewed: legible, to scale, units/source/caveat
  captions present, no 30% line on chart 02, tile values match panel.
- Caveats verified on README (above first chart) / insights / app
  banner+methods / docs / data README: typical≠median sale,
  ZORI≠ACS, ratios≠mortgage, proxy≠burden/30% n/a, Zillow/Census/
  FHFA attribution, FHFA SA (purchase-only) / NSA (all-transactions)
  labels, MT 2005 / ND 2009 / NM+WY 2002 late ZHVI documented in
  docs + data README and verified in trend CSV.
- Determinism: mergesort sorts with explicit tie-breaks in pipeline,
  charts, app, SQL ORDER BY + pandas twins; offline byte-identical.

## 3. Known gaps / defects (see test_report.md §13)

- **D1 minor (doc):** README.md:140–142 coverage parenthetical is
  false — app.py is 100% pytest-covered, not "smoke-tested, not
  pytest-covered / largest uncovered share" (that is
  data_pipeline.py, 61%). 82.24% figure itself correct. Fix wording.
- **D2 minor:** app States tab shows 2021-vs-2025 ranking as a
  dataframe, not the plan §6 dumbbell plot (chart 05 is the dumbbell).
- **D3 cosmetic:** chart 03 top x-ticks fractional years.
- Verdict: **CONDITIONAL PASS** — no critical/major defects; D1 is
  the only fix requested before publish, D2/D3 discretionary.

## 4. Next role's first step (optimizer)

Fix D1 wording in README (coverage 82.24%; app.py 100% via AppTest,
data_pipeline.py 61% live-download builders are the uncovered
share), decide D2/D3, clean gate caches, re-run pytest+coverage and
mypy after any change, re-verify `screenshots/dashboard.png`
(211,100 B, md5 above) exists, then root README/CHANGELOG per
plan §9 (sector Housing, Phase 3) for the publisher.

---

**Optimizer addendum (Stage 5, 2026-12-14) — supersedes the coverage
and screenshot figures above:** after fixing D1–D3 (README coverage
wording; plotly ranking dumbbell in the app States tab per plan §6;
integer year ticks on chart 03, regenerated and viewed), final
coverage is **82.57%** (30 passed; app.py 100%, data_pipeline.py 61%
is the largest uncovered share) and the final real screenshot
(recaptured on port 8504 after the app change) is
`screenshots/dashboard.png` **211,107 B, md5
`ec8d78b7066121f8342e7b59a819bd46`**. Historical figures above are
left as recorded at their stage.
