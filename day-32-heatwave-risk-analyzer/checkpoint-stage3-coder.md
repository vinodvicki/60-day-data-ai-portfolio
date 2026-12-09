# Checkpoint — Stage 3 (Coder), Day 32 Heatwave Risk Analyzer

- **Date:** 2026-12-09
- **Day folder:** `day-32-heatwave-risk-analyzer/` (repo `vinodvicki/60-day-data-ai-portfolio`, branch main)
- **Sources of truth:** `research_brief.md` (verified 2026-12-09), `plan.md` (2026-12-09 ~06:10 PST); plan wins on disagreement.
- **Scope:** descriptive only — no predictive ML. HRI = 0.5 × Exposure Score + 0.5 × RPL_THEMES; tiers = HRI quintiles. Hot-months proxy labelled "monthly-mean proxy, NOT a count of days ≥ 90 °F" on every surface.

## Files changed (all inside the day folder)

- `src/data_pipeline.py` — live fetch (NOAA nClimDiv tmax/tmpc + CDC/ATSDR SVI 2022), exposure/HRI index, 7 processed CSVs, offline + synthetic modes.
- `src/make_charts.py` — 5 charts (county choropleth from Plotly GeoJSON via matplotlib polygons; tile-grid cartogram fallback).
- `src/app.py` — Streamlit dashboard (7 sections, reads only processed CSVs + `data_source.json` + chart PNGs).
- `tests/conftest.py`, `tests/test_pipeline.py` (24 tests), `tests/test_make_charts.py` (5 tests), `tests/test_smoke.py` (8 tests), `tests/test_offline.py` (4 tests).
- `notebooks/analysis.ipynb` — 14 cells, unexecuted source (0 cells with outputs).
- `README.md`, `data/README.md`, `outputs/insights_summary.md` — all published numbers verified against the committed CSVs.
- `data/data_source.json` — fetch record, join stats, normalisation min/max, quintile cut points.
- `.gitignore` — narrowed raw-cache patterns (see Defect 5).
- `screenshots/dashboard.png` — real capture of the running app (1440×7000, 1,443,898 bytes, md5 `33205c71fdc7ee70a34608e044a87c70`).
- `.venv/` — Python 3.12.3 venv with pinned deps (pandas 3.1.1, numpy 2.5.5, matplotlib 3.11.2, plotly 7.1.0, streamlit 1.67.0, requests 2.34.2, pytest 9.2.0, pytest-cov 7.1.0, jupyter 1.1.1, nbformat 5.11.1; dev: ruff 0.17.4, black 26.10.1, mypy 2.4.1). Playwright installed venv-only (NOT in requirements.txt); Chromium binary used: `~/.cache/ms-playwright/chromium-1187/chrome-linux/chrome`.

## Gate results (exact numbers)

| Gate | Result |
|---|---|
| `black --check src tests` | PASS |
| `ruff check src tests` | PASS |
| `python -m mypy src tests` (strict-by-default) | PASS — "Success: no issues found in 9 source files" |
| `pytest --cov=src --cov-fail-under=30` | **41 passed, 0 failed; coverage 69.39%** (threshold 30). Per-module: `data_pipeline.py` 67%, `make_charts.py` 93%, `app.py` 0% (exercised by smoke test, not pytest — expected per portfolio AGENTS.md). Coverage figure **69.39%** is pinned verbatim in README.md and here. |
| pytest from portfolio root (conftest bootstrap check) | 41 passed in 11.25 s |
| Notebook `nbconvert --execute` | exit 0, 14 cells, **0 error cells** (final run `/tmp/nb_final.ipynb`, 24,375 bytes). A copy executed from `/tmp` fails with a clear `FileNotFoundError` (root resolved from the notebook's own location). |
| Streamlit smoke | Port **8502**; GET `/` → 200, GET `/_stcore/health` → 200; screenshot 1440×7000, 1,443,898 bytes, md5 `33205c71fdc7ee70a34608e044a87c70`; server killed, port verified free. |
| `orchestrator validate` (from inside the day folder: `python3 ../agents/orchestrator.py --day 32 validate`) | **10/11** — only the data-size rule fails (see Known gap). Note: the summary's `../../agents/` path was wrong; the orchestrator is at `../agents/orchestrator.py` from the day folder. |

## Data (live run, procdate 20261207)

- 7 processed CSVs, total 2,744,542 bytes (< ~4 MB budget): heat_exposure 3,107 rows; vulnerability 3,144 rows; county_risk 3,098 rows; summer_tmax_annual 93,210 rows (1.74 MB); top20_priority 20 rows; state_summary 47 rows; county_centroids 3,221 rows.
- Join: 3,142 heat counties (3,107 CONUS), 3,144 SVI rows fetched, **3,098 joined**; 35 non-CONUS SVI dropped; 9 unmatched heat (CT historic counties + nClimDiv extra MD 24511); 11 unmatched SVI (CT planning regions, DC, Lexington City VA).
- Quintile cut points: p20 0.2797, p40 0.3912, p60 0.5070, p80 0.6447. Tier counts: Very high 620, High 620, Moderate 619, Low 619, Very low 620.
- Offline rebuild reproduces all 7 processed CSVs **byte-identically** (md5-verified) and does not clobber `data_source.json` (md5 unchanged).
- Raw build cache (git-ignored, NOT committed) — frozen-tree manifest for the publisher:
  - `data/raw/climdiv-tmaxcy-v1.0.0-20261207` — 40,923,036 bytes, md5 `af49339f4bccff8a97812f2ad8c9aacc`
  - `data/raw/climdiv-tmpccy-v1.0.0-20261207` — 40,923,036 bytes, md5 `9d4148a6bfb51ffbb1406fd3cc751fc4`
  - `data/raw/geojson-counties-fips.json` — 3,216,816 bytes, md5 `9de336f8036cf8c121b9ae8852c878dc`
  - Raw total 85,062,888 bytes; processed total 2,744,542 bytes; `data/` total 87,819 KB per the validator.

## Key findings (verified against committed CSVs)

- Top county: **Yuma County, AZ — HRI 0.9420** (exposure 0.8862, RPL 0.9978, summer mean 105.49 °F, anomaly +2.44 °F, hot months 144, trend +1.08 °F/decade). Imperial, CA 0.9206 (hottest summer, 106.15 °F). Top 5: Yuma, Imperial, Zapata TX 0.8939, Dimmit TX 0.8895, Maverick TX 0.8882. Top 20: 15 TX, 2 AZ, 2 CA, 1 NM.
- HRI range 0.1045–0.9420, mean 0.4591. Mean summer 85.60 °F, mean anomaly +0.75 °F; 1,051 counties warmed >+1 °F, 223 >+2 °F (max +3.26); mean trend +0.421 °F/decade; 2,837 of 3,098 counties warming.
- Quadrants (0.5/0.5 split): high–high 515 (16.6%), hot-but-resilient 143, mild-but-vulnerable 1,030, low–low 1,410. Correlation exposure vs RPL_THEMES 0.469.
- States by mean HRI: AZ 0.7414, TX 0.6820, NM 0.6816, MS 0.6377, LA 0.6367; lowest ND 0.2561. Most Very-high counties: TX 167, GA 75, MS 46.
- Very-high tier vs Very-low: mean summer 91.20 °F vs 81.76 °F (gap 9.44 °F); mean hot months 66.4 vs 3.7; socioeconomic theme 0.8527 vs 0.1341; minority theme 0.8317 vs 0.2426.
- National annual: 1995: 85.58 °F → 2024: 86.47 °F (+0.89); warmest year 2011 (87.73 °F), coolest 2004 (82.60 °F).

## Hand-validation (2026-12-09)

- Yuma County recomputed independently with `awk` from the raw nClimDiv file (key `02027`): summer mean 105.4911 → 105.49, baseline 103.0500 → 103.05, anomaly 2.4411 → 2.44, hot months 144 — all diff 0.00 vs CSV.
- HRI recomputed in plain Python from published components and recorded min/max (normalised 0.9845/0.8353/0.9863/0.7385 → exposure 0.8862 → HRI 0.9420, diff 0.0). Recorded in `data/README.md` "Manual validation".

## Defects fixed in-stage

1. **FIPS state-code mapping.** The brief's "FIPS key = state code + county code" is half wrong: nClimDiv county code (chars 3–5) IS the FIPS county code, but the state code (chars 1–2) is nClimDiv's own sequential numbering (01 AL … 48 WY, 49 HI, 50 AK — per `county-readme.txt`). First live run joined only 1,595 of 3,142. Fix: `NCLIMDIV_TO_FIPS_STATE` dict in `parse_nclimdiv`. Also: the brief said nClimDiv is CONUS-only, but the file ships HI + AK too (35 counties, excluded as non-CONUS). Documented in `data/README.md`.
2. **concat union reintroducing AK/HI.** `build_exposure` filtered the frame but called `build_summer_annual` on the unfiltered frame. Fix: pass the filtered frame; filter non-CONUS inside `build_summer_annual` too. Also fixed a missing `]` bracket, a `"f=json"` dict-literal typo, and a convoluted `mode` expression in `main()`.
3. **Offline byte-identity.** First offline rebuild differed (max float diff 0.0009; a tier flip at a quintile boundary; a rank swap). Fix: score from published precision — round exposure components to 2 dp and RPL_THEMES to 4 dp before scoring; `compute_exposure_score` rounds to 4 dp; `compute_hri` rounds HRI to 4 dp and uses rounded cut points; deterministic tiebreak sorts. Offline trend check max diff 0.0067 °F/decade (documented).
4. **hot_months written as float** (`144.0`). Fix: skip `hot_months` in the float-rounding loop in `join_and_index`.
5. **`.gitignore` vs orchestrator rule.** Plan §5.17's `data/raw/*` is in the orchestrator's `BROAD_DATA_EXCLUDES` set, so validate failed the `.gitignore` check (9/11). Fix: per-file patterns `data/raw/climdiv-*` + `data/raw/geojson-counties-fips.json` (Day 31 precedent used `data/raw/*.zip`). Same ignore effect, validate now passes that check (10/11).
6. **Smoke screenshot was viewport-only (1440×900).** Streamlit scrolls an inner container, so `full_page=True` alone captures only the viewport. Fix: tall viewport 1440×7000 (Day 31 precedent) — full dashboard in one capture.
7. **Fresh playwright install expected a newer headless-shell build** (`chromium_headless_shell-1255` not cached). Fix: launch with `executable_path` pointing at the cached `chromium-1187/chrome-linux/chrome`.
8. **Test fixes (3):** `test_build_vulnerability_drops_null_rpl` used `frame["fips"]` on a fixture with column `FIPS`; dashboard attribution test checked a string split across two concatenated literals in `app.py` (now checks substrings); secret scan flagged `plan.md` §5.8, which *documents* the secret patterns as literal text (plan.md/research_brief.md excluded from that scan with a comment).

## Known gap (for the publisher)

- **Validate 10/11 — data-size rule.** The validator walks `data/` without honouring `.gitignore`, so the git-ignored raw cache (~85 MB) plus the committed `data/processed/summer_tmax_annual.csv` (1.74 MB, over the 1 MB per-file cap) trip it. The publisher should add a named Day 32-only exemption for these four files (Day 28/31 precedent — the orchestrator's exemption list is not to be weakened by the coder):
  - `data/raw/climdiv-tmaxcy-v1.0.0-20261207` (40,923,036 bytes)
  - `data/raw/climdiv-tmpccy-v1.0.0-20261207` (40,923,036 bytes)
  - `data/raw/geojson-counties-fips.json` (3,216,816 bytes)
  - `data/processed/summer_tmax_annual.csv` (1.74 MB — county×year, 93,210 rows; the plan budgets it < 2 MB and forbids dropping rows, so it cannot fit under 1 MB)
  - With those four exempt, counted `data/` is ~0.96 MB and no other file exceeds 1 MB.
- Map draws 3,097 of 3,098 counties: Oglala Lakota County, SD (46102) has no polygon in the GeoJSON (still carries old Shannon County code 46113); footnote on the chart and dashboard says so. Not a defect — no invented geometry.

## Next role's first step (tester)

Re-run the gates in the coder's venv (already provisioned): `pytest --cov=src --cov-fail-under=30`, Streamlit smoke on a fresh port with a real screenshot, and manual validation of one metric from the committed CSVs. Do not re-run the live fetch — the data is already verified in the tree.
