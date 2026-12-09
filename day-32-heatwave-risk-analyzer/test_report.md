# Day 32 — Heatwave Risk Analyzer: Test Report (Stage 4, Tester)

- **Date:** 2026-12-09
- **Day folder:** `day-32-heatwave-risk-analyzer/` (repo `vinodvicki/60-day-data-ai-portfolio`, branch main)
- **Tester venv:** the coder's `.venv` (Python 3.12.3, pinned deps) — no deps installed by the tester.
- **Coverage figure (ONE, pinned verbatim everywhere): 69.39%** (threshold 30).
- **Verdict: CONDITIONAL PASS** — every tester gate passes; the single open item is the pre-declared orchestrator-validate data-size gap (10/11), which is the publisher's job (named Day 32-only exemption). No code defects found.

## 1. py_compile — PASS

Command: `.venv/bin/python -m py_compile src/*.py tests/*.py`
Exit 0. All `src/*.py` + `tests/*.py` compile.

## 2. pytest + coverage — PASS (41 passed, coverage 69.39%)

Command: `.venv/bin/python -m pytest --cov=src --cov-fail-under=30 -q`
Result: **41 passed, 0 failed in 19.04 s; total coverage 69.39%** (threshold 30 reached).
Per-module: `data_pipeline.py` 67%, `make_charts.py` 93%, `app.py` 0% (exercised by the smoke test, not pytest — expected per portfolio AGENTS.md), `__init__.py` 100%.
The 69.39% figure matches the coder's claim exactly — no mismatch. It is pinned verbatim in `README.md` (1 occurrence) and `checkpoint-stage3-coder.md`.

## 3. Lint / format / types — PASS (all clean)

All run from inside the day folder:

| Check | Command | Result |
|---|---|---|
| black | `.venv/bin/python -m black --check src tests` | PASS — "9 files would be left unchanged", exit 0 |
| ruff | `.venv/bin/python -m ruff check src tests` | PASS — "All checks passed!", exit 0 |
| mypy | `.venv/bin/python -m mypy src tests` | PASS — "Success: no issues found in 9 source files", exit 0 |

## 4. Pipeline — offline rebuild — PASS (byte-identical)

Command: `.venv/bin/python src/data_pipeline.py --offline` (exit 0; no live fetch re-run, per instructions).
- All 7 processed CSVs reproduce **byte-identically** (md5-verified before/after): `county_centroids.csv`, `county_risk.csv`, `heat_exposure.csv`, `state_summary.csv`, `summer_tmax_annual.csv`, `top20_priority.csv`, `vulnerability.csv`.
- `data/data_source.json` md5 unchanged — offline mode does not clobber the fetch record.
- Offline trend check printed: `max |recomputed - stored| = 0.0067 degF/decade` (documented by the coder; within the plan's tolerance-based contract).
- Offline rebuild reports: 3,098 counties joined, 3,098 rows in `county_risk.csv`.
- Processed total: 2,744,542 bytes (< ~4 MB budget). Row counts confirmed: heat_exposure 3,107; vulnerability 3,144; county_risk 3,098; summer_tmax_annual 93,210 rows (1,740,556 bytes); top20_priority 20; state_summary 47; county_centroids 3,221.

## 5. Streamlit smoke — PASS (fresh port 8503, screenshot byte-identical to coder's)

- Server: `.venv/bin/streamlit run src/app.py --server.port 8503 --server.headless true`
- `GET /` → **200**; `GET /_stcore/health` → **200**.
- Screenshot: real full-page capture, 1440×7000, via Playwright with the coder's cached Chromium (`~/.cache/ms-playwright/chromium-1187/chrome-linux/chrome`).
  - First capture (no scroll) was 140,579 bytes — mostly blank below the fold: Streamlit lazy-renders content only when scrolled into view. This is a capture-timing artefact, not an app defect.
  - Second capture (scroll-through to trigger rendering, then back to top): **1,443,898 bytes, md5 `33205c71fdc7ee70a34608e044a87c70` — byte-identical to the coder's `screenshots/dashboard.png`** (same size, same md5). The rendered dashboard was visually inspected: title, CONUS-only banner, both attribution lines, KPI row (3,098 counties; highest HRI 0.9420 Yuma County, AZ; CONUS mean summer tmax 85.60 °F; mean warming +0.75 °F; 620 "Very high" counties), priority map, top-20 table, scatter, tier explainer, trend chart, themes chart, county explorer, methodology/footer with the hot-months proxy wording — all present and rendering.
- Server killed afterwards; **port 8503 verified free** (connection refused, HTTP 000).
- Server log: no app-level errors. Observation (not a defect): the log contains 2 watchdog tracebacks, `OSError: [Errno 28] inotify watch limit reached` ("Failed to schedule watch observer for path …/src") — the VM's inotify watch limit, a Streamlit file-watcher environment issue. The app served and rendered fully despite it.

## 6. Manual validation — PASS (independent of the coder's Yuma check)

Recomputed from the committed CSVs (`data/processed/county_risk.csv`, `data/processed/summer_tmax_annual.csv`) plus the normalisation min/max in `data/data_source.json`, in plain Python/pandas:

- **Imperial County, CA (FIPS 06025), summer mean daily max 1995–2024:** mean of its 30 annual Jun–Aug values in `summer_tmax_annual.csv` = **106.147 → 106.15 °F**, vs `county_risk.csv` value 106.15 — **diff −0.003 °F** (rounding to the published 2 dp only).
- **Imperial County HRI recomputed from components:** normalised components 1.0000 / 0.7329 / 1.0000 / 0.6577 → exposure 0.8477 → HRI = 0.5×0.8477 + 0.5×0.9936 = **0.9206**, vs CSV 0.9206 — **diff 0.0**.
- **Warming counties (trend > 0):** 2,837 of 3,098 in `county_risk.csv` — matches the coder's claim exactly. (Note: `heat_exposure.csv` shows 2,846 — the 9 extra are the unmatched heat counties excluded from the join; expected, not a defect.)
- **Arizona mean HRI:** 0.7414 — matches the coder's claim exactly.
- **Tier counts:** Very high 620, High 620, Moderate 619, Low 619, Very low 620 — match.
- **CONUS means:** summer 85.60 °F, anomaly +0.75 °F — match.

## 7. Chart legibility — PASS (all 5 viewed)

All 5 files exist in `outputs/charts/` and were opened and inspected:

| Chart | Size | Verdict |
|---|---|---|
| 01_priority_map.png | 476,523 B | Legible. Title, 5-tier legend, top-5 annotations (Imperial CA, Yuma AZ, Dimmit TX, Maverick TX, Zapata TX) readable, no overlap; source line notes 3,097/3,098 drawn + Oglala Lakota footnote. |
| 02_exposure_vs_vulnerability.png | 468,248 B | Legible. Axes labelled with units, quadrant shading + counts in source line (high–high 515, hot-but-resilient 143, mild-but-vulnerable 1,030, low–low 1,410), top-10 numbered with key in source line. |
| 03_top20_priority.png | 128,456 B | Legible. All 20 county labels + HRI values readable, stacked 0.5×exposure / 0.5×SVI split visible, legend clear. (Presidio TX and Cameron TX both 0.8478 — a genuine tie.) |
| 04_summer_trend.png | 216,079 B | Legible. Both panels, legend (+0.42 °F/decade, baseline 84.85 °F) readable, no clipping. |
| 05_vulnerability_themes.png | 126,988 B | Legible. Both panels, rotated EP_* x-labels readable, no overlap. |

## 8. Notebook — PASS

- `jupyter nbconvert --to notebook --execute notebooks/analysis.ipynb` → **exit 0, 14 cells, 0 error cells** (executed copy `/tmp/day32_nb_exec.ipynb`, 24,288 bytes).
- Copy executed from `/tmp` (no `data/` present) fails with a clear **`FileNotFoundError: Could not find data/processed/county_risk.csv above the notebook location`** in the first cell (follow-on `NameError`s are cascade from that cell, as expected). Root resolution from the notebook's own location works as designed.

## 9. Frozen-tree prerequisites — PASS

Every file the READMEs reference exists on disk (all 5 charts, `screenshots/dashboard.png`, all 7 `data/processed/*.csv`, `data/data_source.json`, `data/README.md`, `notebooks/analysis.ipynb`, `outputs/insights_summary.md`). `README.md` Visuals section embeds all 5 charts + the dashboard screenshot (verified by grep). The git-ignored raw cache (`data/raw/`, ~85 MB) is correctly NOT part of the pushed tree.

## 10. Orchestrator validate — 10/11 (known gap, publisher's job)

Command (from inside the day folder): `python3 ../agents/orchestrator.py --day 32 validate`
Result: **10/11 checks passed.** All pass except the data-size rule:

> `[FAIL] No huge files committed (data/ < 5 MB total, no file > 1 MB) — data/ = 87819 KB; oversize: ['data/raw/climdiv-tmaxcy-v1.0.0-20261207', 'data/raw/climdiv-tmpccy-v1.0.0-20261207', 'data/raw/geojson-counties-fips.json', 'data/processed/summer_tmax_annual.csv']`

Files tripping it (md5s re-verified by the tester, matching the coder's):

| File | Size | md5 | Status |
|---|---|---|---|
| `data/raw/climdiv-tmaxcy-v1.0.0-20261207` | 40,923,036 B | `af49339f4bccff8a97812f2ad8c9aacc` | git-ignored raw cache — needs named Day 32-only exemption |
| `data/raw/climdiv-tmpccy-v1.0.0-20261207` | 40,923,036 B | `9d4148a6bfb51ffbb1406fd3cc751fc4` | git-ignored raw cache — needs named Day 32-only exemption |
| `data/raw/geojson-counties-fips.json` | 3,216,816 B | `9de336f8036cf8c121b9ae8852c878dc` | git-ignored raw cache — needs named Day 32-only exemption |
| `data/processed/summer_tmax_annual.csv` | 1,740,556 B | `b25c49bd210b2395ed7a248fcaa74162` | committed; plan budgets it < 2 MB and forbids dropping rows — needs named Day 32-only exemption |

With those four exempt, counted `data/` is ~0.96 MB and no other file exceeds 1 MB. **Do NOT weaken the scanner; do NOT "fix" this in the day folder** — the publisher adds the named Day 32-only exemption in `agents/orchestrator.py` (Day 28/31 precedent).

## Defects found

**NONE.** No code, data, chart, notebook, or dashboard defect was found. The only open item is the pre-declared validate 10/11 data-size gap above (publisher's exemption, not a tester/coder fix).

## Observations (not defects)

1. Streamlit server log contains 2 watchdog `inotify watch limit reached` tracebacks (VM environment limit, not an app error); the app served 200s and rendered fully.
2. A tall-viewport screenshot taken without scrolling captures blank lazy-loaded sections; scrolling through the page first produces the complete capture (byte-identical to the coder's).
3. `heat_exposure.csv` counts 2,846 warming counties vs 2,837 in the joined `county_risk.csv` — the 9 unmatched heat counties; expected.
