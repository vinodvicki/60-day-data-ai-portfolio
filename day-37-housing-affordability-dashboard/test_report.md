# Day 37 — Housing Affordability Dashboard: Test Report (Stage 4, Tester)

**Date:** 2026-12-14. **Verdict: CONDITIONAL PASS** — every functional,
data, chart, notebook, smoke and validate gate passes with the exact
numbers below; one minor documentation defect (D1, README coverage
wording) and two minor observations (D2–D3) are for the optimizer.
No code/docs were edited by the tester. The only files written are
this report, `checkpoint-stage4-tester.md`, and the required fresh
screenshot `screenshots/dashboard.png` (supersedes the coder's, §9).

Environment: coder's existing `.venv` (Python 3.12.3), used as-is;
nothing installed. All commands run from inside the day folder
unless stated.

## 1. Tree / file count

49 files on disk excluding `.venv/` and caches — exactly the coder's
claim (54 planned − 5 later-role: `test_report.md`,
`publisher_handoff.md`, checkpoints 4–6). No extra/clutter files.
(Gate runs generated git-ignored `.coverage`, `.mypy_cache/`,
`.pytest_cache/`, `.ruff_cache/`, `__pycache__/` — optimizer to clean
before staging, as usual.)

## 2. Compile / lint / type

- `python -m py_compile src/*.py tests/*.py` → exit 0.
- `black --check src tests` → exit 0, "15 files would be left unchanged".
- `ruff check src tests` → exit 0, "All checks passed!".
- `python -m mypy src tests` (from day folder) → exit 0,
  "Success: no issues found in 15 source files". Matches coder claim.

## 3. Pytest + coverage

`pytest tests/ -q --cov=src --cov-report=term-missing --cov-fail-under=30`
→ **30 passed in 16.44s, total coverage 82.24%** (gate 30 reached).
Per module: `app.py` 100% (92 stmts, 0 miss), `affordability_metrics.py`
100%, `tile_map.py` 100%, `sql_queries.py` 99% (miss line 115),
`make_charts.py` 96% (miss 43, 343–345, 349), `data_pipeline.py` 61%
(300 stmts, 116 miss — live-download builders). One coverage figure
(82.24%) is quoted in README; see defect D1 for its parenthetical.

## 4. Offline pipeline rebuild (byte-identical)

SHA-256 of `data/data_source.json` + all 7 processed CSVs recorded
before, then `python src/data_pipeline.py --offline` → exit 0
("offline rebuild: 7 processed CSVs"), hashes after: **diff empty —
all 7 processed CSVs byte-identical and `data_source.json`
untouched** (sha256 `84dc087e…dcba` before and after). No restore
needed; the 13 downloads were not recreated (only the 4 committed
extracts in `data/raw/`).

## 5. Notebook

- `jupyter nbconvert --to notebook --execute notebooks/analysis.ipynb`
  (output to `/tmp`) → exit 0, 15 cells, **0 error cells**.
- Copy executed from `/tmp` (outside root) → exit 1 with clear
  `FileNotFoundError: data/processed/state_affordability_annual.csv
  not found above notebook` from `_find_root()` — correct behaviour,
  no silent `<cwd>/data` resolution.

## 6. Orchestrator validate

From portfolio root: `python agents/orchestrator.py --day 37 validate`
→ **11/11 checks passed**, exit 0 (run twice: before screenshot
recapture with coder's 190,071 B screenshot, and after recapture
with the tester's 211,100 B screenshot; pytest inside validate
30 passed both times). No exemption used.

## 7. Data sizes, downloads, gitignore, frozen references

- Committed `data/` = **1,383,751 B** total (matches coder claim);
  largest file `data/raw/fhfa_state_hpi_slim.csv` 509,595 B; every
  file < 1,000,000 B, total < 5,000,000 B. `find data -size +999999c`
  returns nothing.
- All **13 download files absent** from `data/raw/` and each present
  as an exact-path line in `.gitignore` (verified one by one:
  2 metro full CSVs, FHFA master, 10 ACS `.dat`). `.gitignore` does
  not exclude `data/` generally; no broad `data/raw/*` pattern.
- Frozen references in README exist on disk: 5 chart PNGs
  (217,852 / 105,354 / 193,676 / 348,272 / 142,839 B),
  `screenshots/dashboard.png`, `data/README.md`,
  `data/data_source.json`, `data/raw/zhvi_state_monthly.csv`,
  `docs/affordability_definitions.md`, `src/sql_queries.py`,
  `src/tile_map.py`. No `[fill…]`/TODO/placeholder tokens in README,
  insights, docs, data README or app.

## 8. Independent hand validation + headline spot-checks

**Hand validation (different state/year from coder's CA 2025):
Texas, 2023**, recomputed from committed raw extracts only
(`zhvi_state_monthly.csv` 12 monthly 2023 values;
`acs_state_income_rent_2021_2025.csv` TX 2023 row):

- 2023 monthly ZHVI mean = $306,464.9932297425 → $306,464.99
  (panel `zhvi_annual_mean_usd` 306464.99; December sensitivity
  $306,107.42 not used).
- ACS median HH income $75,780 (±$472), median gross rent $1,413 (±$7).
- Price-to-income = 306464.9932297425 / 75780 = 4.0441408449 →
  **4.044141**, panel 4.044141, **diff 0.000000 at 6 dp**
  (raw diff −1.55e-7, pure rounding).
- Rent-to-income = 12×1413/75780×100 = 22.3752969121 →
  **22.375297%**, panel 22.375297, **diff 0.000000 at 6 dp**.
- State price-to-rent = 306464.9932297425/(12×1413) = 18.0741326510 →
  **18.074133**, panel 18.074133, **diff 0.000000 at 6 dp**.

**Headline spot-checks against processed CSVs — all match exactly
at published rounding, no mismatch found:**

- 2025 median state price-to-income **4.101947 → 4.10**; highest
  Hawaii **7.889892 → 7.89**, lowest West Virginia **2.800515 → 2.80**
  (51 states incl. DC; CA 7.467282 → 7.47 also verified).
- Rent-to-income median **19.889035% → 19.89%** (2025) vs
  **18.732866% → 18.73%** (2021); Florida highest
  **27.697103% → 27.70%**, North Dakota lowest 15.760623% → 15.76%.
- Growth 2021→2025 (median-state levels, `national_trend_indexed.csv`
  indexes 116.541745 / 122.838384 / 134.652510): ZHVI **+16.54%**,
  income **+22.84%**, gross rent **+34.65%** nominal. (Note: these are
  growth of the median state's level each year, per plan §3.7 — not
  the median of per-state growth rates, which would be
  +23.77% / +21.82% / +29.38%. Wording "for the median state" is the
  plan's placeholder wording and is consistent with the indexed file.)
  Price-to-income rose in **29/51** states (counted directly).
- FHFA purchase-only (SA) vs ZHVI gap 2021→2025: median
  **+6.471546 pp → +6.47 pp**; largest Vermont **+18.418846 → +18.42 pp**
  (FHFA +39.782913%, ZHVI +21.364067%); smallest California
  **−2.463791 → −2.46 pp**. Cross-check file: 102 rows =
  51 purchase-only/SA + 51 all-transactions/NSA, never mixed.
- Metro price-to-rent 2026-10: U.S. **15.866581 → 15.87** (ZHVI
  $364,288.45 / 12×ZORI $1,913.29), San Francisco highest
  **27.291673 → 27.29**, Chicago lowest **13.960348 → 13.96**;
  U.S. 2015-01 13.883596 → 13.88, change **+14.282933% → +14.28%**.
  Monthly file 3,692 rows = 26 × 142 months (2015-01…2026-10);
  latest file 26 rows, 25 ranked + U.S. unranked last.
- Insights-only numbers also verified: Florida PTI 4.756008 → 4.75,
  Montana PTI 5.913645 → 5.91 with rent ratio 18.801800% → 18.80%.
- Panel: 255 rows = 51 × 2021–2025, PR absent; join audit 10 steps
  (ACS 260 incl. PR → 255; metro RegionID join 739 in both,
  156 ZHVI-only, 15 ZORI-only; top-25 no substitution).
- Trend file 1,377 rows (51 × 2000–2026); 2026 partial for all 51
  (`months_in_year` 10, `is_partial_year` true), excluded from panel.
  Late ZHVI starts verified in data: MT first annual mean 2005,
  ND 2009, NM/WY 2002, 2000-base index blank for those four.

## 9. Streamlit smoke + screenshot (mandatory gate)

Fresh port **8503** (coder used 8502; nothing was listening on
850x before). `streamlit run src/app.py --server.port 8503
--server.headless true`:

- `GET /` → **HTTP 200** (7,863 B shell); `GET /_stcore/health` →
  **HTTP 200**, body `ok`.
- Real full-page screenshot via Playwright with cached
  `chromium_headless_shell-1248` `executable_path`
  (`~/.cache/ms-playwright/chromium_headless_shell-1248/chrome-headless-shell-linux64/chrome-headless-shell`),
  viewport 1600×1400, waited for KPI text and the tile-map `<img>`
  (natural size 1460×445, complete) before capture. (A first capture
  at 6 s missed the still-rendering map image and was discarded/
  overwritten — final file below is the verified one.)
- **Final `screenshots/dashboard.png`: 211,100 B,
  md5 `3bc8f3d9d9819b641a7015fdc6cd0d7a`** — this supersedes the
  coder's capture (190,071 B, md5 `349e386c4b8d8e2310f72f5089bd49bb`).
  Viewed: title, 5 tabs, caveat banner above first chart, KPIs
  4.10 years / 19.9% / HI 7.9 / WV 2.8 / 15.9, attribution caption,
  both tile-grid panels with labelled tiles and colourbars — all
  legible, no overlap or blank regions in the content area
  (full-page capture has white space below the fold content).
- Server killed (pid verified gone), **port 8503 verified free**
  (`ss` shows no listener; health endpoint unreachable afterwards).
- Server log: no app exception; the only traceback is the known
  sandbox `OSError: [Errno 28] inotify watch limit reached` from
  Streamlit's file watcher (same as coder's run) — rendering was
  unaffected. Not an app defect, but the log is therefore not
  literally traceback-free in this sandbox.

## 10. Charts — visual check (all 5 PNGs read)

1. `01_tile_grid_affordability_map.png` — 51 labelled tiles per panel
   (abbreviation + value), sequential colour scales with unit
   colourbars ("years of median HH income", "% of median HH income"),
   values match panel at 1 dp / whole % (HI 7.9, CA 7.5, WV 2.8;
   FL 28%, CA 25%). Caption carries screening-ratio / not-mortgage /
   DC city-state / proxy caveats + source note. Legible; caption is
   small at README width but readable. Geography is a recognisable
   tile grid (AK/HI offset, ME top-right, TX/FL separated).
2. `02_price_vs_rent_to_income_scatter.png` — axes with units, median
   dashed lines (19.89%, 4.10), extremes labelled (HI, CA, MA, MT,
   DC flagged, FL, ND, IA, KS, WV), **no 30% line** and caption
   explicitly says why. Scatter axes truncated (x ≈15.4–28.2,
   y ≈2.55–8.15) — appropriate for a scatter, points to scale.
3. `03_indexed_trends_fhfa_crosscheck.png` — top: indexed
   2021=100 nominal lines ending ≈116.5 / 122.8 / 134.7, title states
   median-state/not-population-weighted; x ticks show fractional
   years (2021.0, 2021.5…) — cosmetic only (D3). Bottom: FHFA
   purchase-only (SA) vs ZHVI growth scatter with equal-growth line,
   gap extremes labelled (VT, MS, CA, NV — largest/smallest gaps);
   the two leftmost points (DC, LA; negative/near-zero ZHVI growth)
   are unlabelled but are not gap extremes. Units + FHFA
   growth-only caption + source note present.
4. `04_metro_price_to_rent.png` — top: 2015–2026 lines, U.S. +
   highest (San Francisco) / median metro (Dallas, 13th of 25) /
   lowest (Chicago) highlighted, rest light grey; y truncated
   (≈11–37) as is normal for line trends, axis labelled
   "ZHVI / 12 x ZORI". Bottom: latest-month (2026-10) ranking bars
   for all 25 metros from zero, U.S. dashed marker 15.9, order
   matches `metro_price_to_rent_latest.csv`. Caption: ZORI market-rent
   concept, not comparable to state ACS, not "overvalued" + source.
5. `05_state_ranking_2021_vs_2025.png` — dumbbell for all 51 states
   ranked by 2025, 2021 vs 2025 markers + legend, x in years;
   HI/CA separation and DC/LA falls visible and consistent with the
   panel. Caption carries MOE/small-gaps + screening-ratio caveats
   + source note. Legible at full size.

All charts: title, axis units, source note, caveat caption where a
ratio appears — per plan §6.

## 11. Caveat wording surfaces

Checked README (caveats above first chart), `outputs/insights_summary.md`,
`src/app.py` (banner on every tab + Methods tab), `docs/affordability_definitions.md`,
`data/README.md`:

- Typical ≠ median sale price: present in all five surfaces.
- ZORI ≠ ACS rent, no state ZORI, never spliced/averaged/jointly
  ranked: README, insights, app, docs, data README — present.
- Ratios ≠ mortgage affordability, no buy/rent advice: README,
  insights, app, docs ("cannot claim" section) — present
  (data README is provenance-only, appropriately silent).
- Rent proxy ≠ renter burden, 30% threshold does not apply, no
  "% cost-burdened": README, insights, app banner + methods, docs —
  present; chart 02 draws no 30% line.
- Attribution Zillow Research (ZHVI/ZORI) / U.S. Census Bureau ACS
  1-year / FHFA not-endorsed: present in README, insights, app,
  docs, data README.
- FHFA SA/NSA labels: purchase-only = SA, all-transactions = NSA,
  named in README, app methods, docs, data README, chart 03 axis,
  and per-row `index_basis` in the cross-check CSV. Insights names
  purchase-only (SA); it does not mention the all-transactions
  sensitivity (acceptable — headline is primary flavour only).
- MT/ND/NM/WY late ZHVI starts: documented in
  `docs/affordability_definitions.md` and `data/README.md` with years
  (MT 2005, ND 2009, NM/WY 2002) and verified against the trend CSV
  (§8). Not repeated in README/insights/app methods — acceptable,
  panel years 2021–2025 are complete for every state.

## 12. Determinism spot-check

Sorts carry explicit tie-breaks with `kind="mergesort"` throughout:
panel `["year","state_abbr"]`, metro monthly
`["size_rank","region_id","month"]`, metro latest
`["price_to_rent","metro"]`, FHFA cross-check
`[flavour-order,"state_abbr"]`, ranked states
`["price_to_income","state_abbr"]`, chart ranking
`[2025,"state_abbr"]`, app tables likewise; SQL Q1–Q6 `ORDER BY`
clauses all end with `state_abbr ASC` / `metro ASC` tie-breaks, and
the pandas twins mirror them. Offline rebuild byte-identical (§4)
is the end-to-end determinism proof.

## 13. Defects

- **D1 (minor, documentation — optimizer fix):** `README.md` lines
  140–142: "Coverage: 82.24% (app.py is smoke-tested, not
  pytest-covered — the expected largest uncovered share)" is false
  as measured: `app.py` is **100% covered** (92 stmts, 0 miss, via
  AppTest) and the largest uncovered share is `data_pipeline.py`
  (61%, 116 missed statements, live-download builders). Fix the
  parenthetical; the 82.24% figure itself is correct and consistent.
- **D2 (minor, plan deviation — optimizer to confirm/accept):**
  Dashboard States tab (`src/app.py` `states_tab`) shows the
  2021-vs-2025 ranking as a dataframe, not a dumbbell plot as plan
  §6 specifies ("ranking dumbbell"); the static chart 05 is the
  dumbbell. Data shown are correct and sorted with tie-break.
- **D3 (cosmetic):** Chart 03 top panel x-axis ticks are fractional
  years (2021.0, 2021.5, …) instead of integer years. No data impact.
  Also noted, not a defect: `national_trend_indexed.csv` carries
  median-state ZHVI back to 2015 (income/rent NaN before 2021),
  slightly beyond the plan §5 schema wording; chart/app filter to
  2021–2025 and values are correct.

No critical or major defects. Nothing blocks the optimizer once D1
wording is corrected (D2/D3 at optimizer/publisher discretion).

## 14. Plan §8 checklist (tester view)

1. Anchors/data-size/downloads/data_source — PASS (§6–§8; anchors
   as asserted by coder and consistent with committed extracts).
2. Panel 255, PR dropped/audited, annual-mean + December column,
   MOEs, partial 2026 excluded — PASS.
3. Three ratios exact, ×12, proxy labelling, no 30% line, state vs
   metro separate — PASS (hand validation §8).
4. Tile map 51 tiles both panels + 4 other charts with units/source
   — PASS (§10).
5. Metro U.S. + top 25 by SizeRank, RegionID join, audit, monthly
   2015-01…2026-10 — PASS.
6. FHFA purchase-only primary + all-transactions sensitivity,
   SA/NSA named, growth-only — PASS.
7. SQL Q1–Q6 parity (pytest), no Power BI artefacts — PASS.
8. Dashboard tabs/banner, real screenshot smoke gate, notebook
   0 errors — PASS (§5, §9; D2 minor).
9. black/ruff/mypy clean, pytest green, coverage 82.24% ≥ 30,
   offline byte-identical, synthetic refusal tested (pytest) — PASS.
10. Caveats §8.1 in README/app/insights/docs, attribution, numbers
    traced, hand validation recorded — PASS (§8, §11; D1 wording).
11. Validate 11/11 no exemption — PASS; frozen-tree/root-README/
    live-GitHub items are publisher's (references verified §7).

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
