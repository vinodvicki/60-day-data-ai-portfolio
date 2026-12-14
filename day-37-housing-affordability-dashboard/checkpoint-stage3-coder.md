# Day 37 — Checkpoint Stage 3: Coder

**Date:** 2026-12-14. **Role:** coder only. Built exactly plan §5;
no GitHub push/write, no endpoint re-search (brief URLs verbatim).

## 1. What was produced (day folder `day-37-housing-affordability-dashboard/`)

49 of the 54 planned files (the other 5 — `test_report.md`,
`publisher_handoff.md`, checkpoints 4–6 — belong to later roles and
were not fabricated). No extra/clutter files; caches removed.

- Config: `pyproject.toml`, `requirements.txt`, `src/requirements.txt`
  (same Day 36 pins verbatim, headers say Day 37), `.gitignore`
  (13 exact download paths + synthetic pattern; does NOT exclude
  `data/`), `.pre-commit-config.yaml`, `LICENSE`. `.venv/` created
  (Python 3.12.3; pandas 3.1.1, numpy 2.5.5, matplotlib 3.11.2,
  plotly 7.1.0, streamlit 1.67.0, requests 2.34.2, pytest 9.2.0,
  pytest-cov 7.1.0, jupyter 1.1.1, nbformat 5.11.1; dev black 26.10.1,
  ruff 0.17.4, mypy 2.4.1; playwright 1.66.0 in venv only as smoke
  tool, NOT in requirements.txt). No new dependency.
- `src/__init__.py`, `src/affordability_metrics.py` (ratios/indexes,
  state/FIPS table), `src/tile_map.py` (original 51-tile grid, shared
  chart/app), `src/data_pipeline.py` (live fetch + anchor asserts +
  slim extracts + processed + audit + `data_source.json`; offline
  byte-identical; synthetic seed-42 refusal), `src/sql_queries.py`
  (Q1–Q6 + pandas twins), `src/make_charts.py` (5 PNGs),
  `src/app.py` (Streamlit 5 tabs, caveat banner every tab, tile map,
  plotly scatter/lines only, no choropleth).
- Data: `data/raw/zhvi_state_monthly.csv` (303,775 B as downloaded),
  `acs_state_income_rent_2021_2025.csv` (255 rows, MOEs),
  `metro_zhvi_zori_slim.csv` (3,692 rows = 26 × 142),
  `fhfa_state_hpi_slim.csv` (10,914 rows, 2000Q1+, basis labelled);
  `data/data_source.json` (14 sources, SHA-256/bytes/rows,
  `synthetic: false`); 7 processed CSVs per plan schemas (panel 255,
  trend, national, metro monthly 3,692, metro latest 26, FHFA
  cross-check 102, join audit 10 steps). Committed `data/` =
  1,383,751 B, every file < 1 MB. The 13 large downloads were
  git-ignored by exact path AND deleted before validate.
- `outputs/charts/01…05_*.png` (all viewed, legible, units + source
  notes + caveat captions, no 30% line), `outputs/insights_summary.md`
  (3 findings + 1 recommendation), `README.md` (caveats §8.1 above
  first chart, headline placeholders filled), `data/README.md`
  (provenance + hand validation), `docs/affordability_definitions.md`,
  `notebooks/analysis.ipynb` (15 cells, executed, 0 error cells,
  `_find_root()`; a copy executed from `/tmp` fails with a clear
  `FileNotFoundError`), `screenshots/dashboard.png` (real capture).

## 2. Verified numbers / gates (from inside the day folder unless stated)

- **Live pipeline** `python src/data_pipeline.py` exit 0 (run twice;
  second run only fixed ACS row-count semantics in `data_source.json`,
  processed bytes unchanged). Anchors asserted exactly: ZHVI state
  51 rows × 320 months 2000-03-31…2026-10-31 (CA 2026-10 $760,612,
  WV $175,778 within drift tolerance); ZORI metro 754 rows, U.S.
  $1,913/mo; ZHVI metro 895 rows, U.S. $364,288; ACS 52 state rows
  incl. PR per file, 51 after PR drop, 2024 AL income $66,659 /
  rent $1,077 exact; FHFA purchase-only state 7,293, all-transactions
  10,557, 51 place_ids. Metro RegionID join: 739 in both, 156
  ZHVI-only, 15 ZORI-only; top-25 by SizeRank, no substitution
  (max SizeRank 25). FHFA basis measured: purchase-only `index_sa`,
  all-transactions NSA only — labelled per row, never mixed.
- **Headlines** (from committed CSVs, filled everywhere consistently):
  2025 median state price-to-income 4.10 years, Hawaii highest 7.89,
  West Virginia lowest 2.80; median rent-to-income 19.89% in 2025 vs
  18.73% in 2021 (Florida highest 27.70%, North Dakota lowest
  15.76%); 2021→2025 median-state ZHVI +16.54% vs income +22.84% vs
  gross rent +34.65% nominal, price-to-income rose in 29/51 states;
  FHFA purchase-only vs ZHVI growth median gap +6.47 pp, Vermont
  +18.42 pp, California −2.46 pp; metro price-to-rent 2026-10 U.S.
  15.87, San Francisco 27.29 highest, Chicago 13.96 lowest, U.S. up
  14.28% from 13.88 in 2015-01.
- **Offline** `--offline` rebuild byte-identical (sha256 of all 7
  processed CSVs unchanged; also `tests/test_offline.py` in a tmp
  copy, `data_source.json` untouched).
- **Lint/type:** `black --check src tests` clean; `ruff check src
  tests` clean; `python -m mypy src tests` clean (15 files).
- **Tests:** `pytest tests/ -q --cov=src --cov-fail-under=30` →
  **30 passed, coverage 82.24%** (ONE figure, quoted in README;
  app.py 100% via Streamlit AppTest + smoke, sql 99%, charts 96%,
  tile_map/metrics 100%, data_pipeline 61% — live-download builders
  are the uncovered share). SQL Q1–Q6 parity vs pandas twins
  (counts exact, ratios tol 1e-6) in `tests/test_sql.py`.
- **Notebook:** `nbconvert --execute` exit 0, 0 error cells.
- **Streamlit smoke:** fresh port **8502**, HTTP 200 on `/` and
  `/_stcore/health` ("ok"), real screenshot captured and viewed
  (KPIs 4.10 years / 19.9% / HI 7.9 / WV 2.8 / 15.9, caveat banner +
  tile map visible), **190,071 B, md5 349e386c4b8d8e2310f72f5089bd49bb**,
  server killed, port 8502 verified free. Note: playwright 1.66.0's
  default chromium build (1259) is not in the local cache; screenshot
  used cached `chromium_headless_shell-1248` via `executable_path`.
  Server log showed the known sandbox inotify watch-limit OSError
  after render; app rendered correctly throughout.
- **Hand validation** (California 2025, from committed extracts;
  recorded in `data/README.md`): annual-mean ZHVI $762,850.08 /
  income $102,159 = price-to-income **7.467282**, diff **0.000000**
  at 6 dp vs panel; rent-to-income 25.372214%, diff 0.000000;
  state price-to-rent 29.430945, diff 0.000000.
- **Orchestrator:** `python agents/orchestrator.py --day 37 validate`
  from portfolio root → **11/11 checks passed** (13 downloads deleted).

## 3. Known gaps / defects

- ZHVI coverage starts later for MT (2005), ND (2009), NM/WY (2002):
  early annual means blank/fewer months, 2000-base index blank for
  those four; a few other early state-years miss one month. Flagged
  via `months_in_year`/`is_partial_year`, documented in
  `data/README.md` + definitions; panel years 2021–2025 complete.
  This is source reality, not a build defect.
- Slim extracts carry a one-line `# audit:` comment header (live-join
  counts) so the offline rebuild reproduces `join_audit.csv` from
  extracts only; documented in `data/README.md` (read with
  `comment="#"`).
- No root README/CHANGELOG/GitHub touched (optimizer/publisher).
- Playwright browser-build cache mismatch noted above (tester:
  use `executable_path` to the 1248 headless shell, or install).

## 4. Tester's first step

Use the existing `.venv` (do not reinstall): re-run
`pytest tests/ -q --cov=src --cov-report=term-missing --cov-fail-under=30`
(expect 30 passed, 82.24%), then the mandatory Streamlit smoke on a
fresh port ≥8502 (HTTP 200 `/` + `/_stcore/health`, fresh screenshot
to `screenshots/dashboard.png`, kill, verify port free), hand-validate
one metric from the committed extracts, and check chart legibility —
especially chart 01 tile labels and chart 03 FHFA/ZHVI divergence.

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
