# Day 41 — Plan (Stage 2 Planner, 2026-12-18)

Source of truth for Stages 3–6. Endpoints/params/definitions are copied
from `research_brief.md` (verified 2026-12-18) and never re-searched.
If brief and plan disagree, this plan wins; the one refinement is noted
in §4. Roadmap entry: **Solar Energy Generation Analyzer** — "Estimate
relationships among sun exposure, weather, and generation using
appropriate open datasets. GitHub deliverable: Solar yield comparison
and generation chart." Sector: Energy & Sustainability.

## 1. Problem and audience

How strongly do sun exposure (radiation), cloud and temperature explain
Germany's measured solar PV feed-in once the fleet itself is growing
~15%/yr — and how much modelled yield (kWh/kWp) separates five German
cities? Audience: energy/data practitioners, rooftop-PV owners and
analysts who need the weather signal separated from capacity growth,
not a black box and not a sales estimate. Two quantities are never
conflated: **measured** national feed-in (SMARD, excludes
behind-the-meter self-consumption) vs **modelled** city yield (ERA5
weather × assumed performance ratio). Neither is a site survey, a
production guarantee, or grid-operation advice.

## 2. Questions

1. Relationships: Pearson r of daily feed-in (GWh) vs 5-city mean
   radiation / daytime cloud / temperature — raw, per-year
   (detrended), and per-city for radiation. Does cloud add anything
   once radiation is in the model (collinearity)? What sign/magnitude
   does temperature take?
2. Yield comparison (roadmap deliverable): modelled specific yield
   kWh/kWp/day and /month by city (Hamburg, Berlin, Cologne,
   Frankfurt, Munich) at PR 0.80 (sensitivity 0.75/0.85), vs realised
   national yield — daily GWh per unit 5-city radiation, per year,
   plus the capacity-factor-proxy series. How large is the
   north–south city gap, and how fast is realised yield rising with
   fleet growth?
3. Predictive check: on a chronological 80/20 holdout, does weather
   beat last year? Seasonal-naïve (lag 364) vs radiation-only OLS vs
   full ridge (radiation + cloud + temp + trend + Fourier), winner by
   WAPE (pre-registered, §4); losers published too.

## 3. Data (frozen; brief is the verified source)

- **SMARD (Bundesnetzagentur), filter 4068** = realised PV generation,
  region DE (125 is the forecast — never use). CC BY 4.0, attribution
  "Bundesnetzagentur | SMARD.de", no key. URLs verbatim:
  `https://www.smard.de/app/chart_data/4068/DE/index_hour.json` and
  `https://www.smard.de/app/chart_data/4068/DE/4068_DE_hour_{ts}.json`.
  Value = MWh in that hour (= mean MW); epoch-ms UTC interval start.
  Sequential requests, descriptive User-Agent, retry with backoff
  (Day 40 lesson: a stalled block must not trigger synthetic fallback
  — harden fetch, e.g. bounded workers/retries, before any fallback).
  Night floor ≈53 MWh/h is metering noise: keep as-is, clip only for
  display if labelled. Trim future `null` hours in the newest block.
- **Open-Meteo archive (ERA5 reanalysis, modelled — label it so
  everywhere)**, one hourly call per city, verbatim pattern:
  `https://archive-api.open-meteo.com/v1/archive?latitude={lat}&longitude={lon}&start_date={YYYY-MM-DD}&end_date={YYYY-MM-DD}&hourly=shortwave_radiation,cloud_cover,temperature_2m&timezone=UTC`
  Cities: Hamburg 53.551,9.993 · Berlin 52.520,13.405 ·
  Cologne 50.938,6.960 · Frankfurt 50.110,8.682 · Munich 48.137,11.575.
  **Always `timezone=UTC`** (verified trap: `Europe/Berlin` applies
  fixed +01:00, shifting summer days 1 h); convert to Europe/Berlin
  in pandas, aggregate daily ourselves, never use API daily
  aggregates for the primary series. Record API-snapped lat/lon and
  elevation per city. CC BY 4.0, attribution to Open-Meteo, free tier
  non-commercial; 5 calls is trivial vs limits. Radiation is GHI
  (W/m², preceding-hour mean), not panel-plane irradiance.
- **Window:** analysis 2024-01-01 → last complete Europe/Berlin day
  present in **both** sources (ERA5 ~5-day lag binds; expect
  ≈2026-12-11, ≈1,075 daily rows; coder freezes exact end in
  `data_source.json`). **Warm-up confirmed yes:** SMARD hourly also
  fetched from 2023-01-01, used only for the CF proxy (§4) and
  lag-364 availability; weather fetch and all headline stats start
  2024-01-01. DST days have 23/25 Berlin hours — keep, count in an
  `hours` column, never pad. Cross-check 2–3 daily totals against
  SMARD `day` yearly blocks; report any mismatch >0.1%, don't hide it.
- **Daily layout (analysis grain = Berlin day):**
  - National: `date, generation_mwh, generation_gwh, peak_mw,
    peak_hour_berlin, hours, cf_proxy, p99_hourly_mw_trailing365`.
  - Per city and 5-city simple mean: `radiation_kwh_m2_day`
    (= Σ hourly W/m² / 1000), `daytime_cloud_pct` (mean cloud % over
    hours with radiation > 0), `temp_mean_c`. Simple mean is the
    national weather proxy; state the unweighted limitation (fleet
    concentrated south/east; no invented weights).
  - Hourly kept only for CF proxy + diurnal chart.
- **Committed data (<1 MB/file, <5 MB/day total, `.gitignore` must
  NOT exclude `data/`):** raw hourly weather JSON (~1.1 MB/city) is
  cache-only — gitignored by exact pattern, regenerable from the
  URLs above, SHA-256 recorded in `data_source.json`. Commit slim
  CSVs only (§5): SMARD hourly split by year (2023 warm-up … 2026,
  each ≈260 KB — a single 4-year file would breach 1 MB), one
  city-daily weather CSV, processed CSVs, `data_source.json` (exact
  URLs, fetch timestamp, snapped coords, row counts, window,
  raw-cache hashes, `synthetic: false`). `--offline`/`--use-cache`
  rebuilds all processed CSVs from committed raw, byte-identical,
  no network, and must not clobber `data_source.json` (provenance
  fields preserved; offline run leaves it unchanged or rewrites it
  identically — tester verifies by hash).
- **Fallbacks (brief order, only on real failure):** (i) SMARD hourly
  fails → SMARD `day` yearly blocks (lose CF proxy + diurnal chart;
  per-year P99 of daily generation as normaliser, said plainly);
  (ii) Open-Meteo hourly fails → daily variables multi-location call
  (brief verbatim; MJ/m² ÷ 3.6; disclose 1-h summer shift);
  (iii) both fail → modelled multi-city yield only, no measured
  claim; (iv) synthetic seed 42, labelled in `data_source.json`,
  `data/raw/*_synthetic.json` gitignored, never overwriting real data.

## 4. Methods (frozen, all original code, numpy/pandas only)

- **Capacity-growth confound — both handlings mandatory:**
  1. CF proxy: `cf_proxy_day = daily_MWh / (24 × P99 of hourly MWh
     over trailing 365 days ending that day, inclusive; numpy
     percentile, linear interpolation)`. Warm-up year gives a full
     window from 2024-01-01 (min-history rule 180 d retained as a
     guard). Label "capacity-factor proxy" always — P99 hourly output
     is weather-dependent and below nameplate; never "the capacity
     factor" unqualified. No future lookahead.
  2. Trend term `days_since_start / 365.25` in the ridge; report as
     implied %/yr fleet growth with caveat (also absorbs curtailment,
     self-consumption share, efficiency drift).
  Sensitivity: generation-vs-radiation scatter coloured by year —
  the upward year shift *is* the confound, shown, not hidden.
- **Modelled city yield:** `kWh_per_kWp_day = radiation_kWh_m2_day ×
  PR`, **PR = 0.80 assumed and labelled** (0.75/0.85 sensitivity in
  text/tables). Weather-only comparison; no city-level measured
  generation exists. **Realised national yield:** per-year ratio and
  regression slope of daily GWh per kWh/m² (5-city mean), plus CF
  proxy. The two yields sit in separate tables/panels, never averaged.
- **Correlations:** Pearson r generation vs radiation/cloud/temp:
  raw pooled, per calendar year, and per-city radiation; n stated.
- **Holdout:** chronological split of analysis rows, train first 80%,
  test last 20% (exact dates/n frozen in `data_source.json`/README;
  state test block is seasonally narrow, ≈mid-2026 into winter, so
  metrics are not annual-average skill). Target daily GWh. Models:
  (a) seasonal-naïve = generation 364 days earlier (expect
  under-prediction from fleet growth — itself a finding);
  (b) radiation-only OLS (intercept + 5-city radiation, `numpy`
  lstsq); (c) ridge: radiation + daytime cloud + temp + trend +
  annual Fourier K=2 (sin/cos of day-of-year/365.25), features
  standardised on train only, **alpha = 1.0 frozen**, intercept
  unpenalised, closed-form solve. No tuning on test, no sklearn
  models (pin exists for parity only). Metrics on test: MAE, RMSE,
  WAPE, R², bias. **Winner = lowest WAPE**; tie within 0.05 pp →
  simpler model (naïve < OLS < ridge). Report coefficient signs as
  estimated (cloud expected to shrink toward 0; temp small/negative)
  — do not force a story.
- *Plan-vs-brief refinement (only one):* brief left chart count and
  ridge alpha open; plan freezes 5 charts (§6, adds diurnal profile
  the brief's hourly fetch enables) and alpha = 1.0. Everything else
  adopts the brief verbatim, including warm-up year = yes.

## 5. File tree (build only these; mirrors Day 40 exactly)

```
README.md  research_brief.md  plan.md  test_report.md
checkpoint-stage1-researcher.md  checkpoint-stage2-planner.md
checkpoint-stage3-coder.md  checkpoint-stage4-tester.md
checkpoint-stage5-optimizer.md  publisher_handoff.md
pyproject.toml  requirements.txt  .gitignore  .pre-commit-config.yaml  LICENSE
data/README.md  data/data_source.json
data/raw/smard_de_pv_hourly_2023.csv   (warm-up year)
data/raw/smard_de_pv_hourly_2024.csv
data/raw/smard_de_pv_hourly_2025.csv
data/raw/smard_de_pv_hourly_2026.csv
data/raw/openmeteo_city_daily_weather.csv
data/processed/{daily_solar,city_daily_yield,monthly_yield_by_city,
  annual_realised_yield,hourly_profile,correlations,
  regression_coefficients,holdout_metrics,holdout_predictions}.csv
src/{__init__.py,data_pipeline.py,solar_model.py,make_charts.py,
  app.py,requirements.txt}
notebooks/analysis.ipynb
outputs/insights_summary.md
outputs/charts/01..05_*.png   (exactly 5, §6)
screenshots/dashboard.png     (real capture, <1 MB)
docs/methods_and_caveats.md
tests/{conftest.py,test_solar_model.py,test_pipeline.py,
  test_offline.py,test_make_charts.py,test_smoke.py}
```
Gitignored, never committed: `.venv/`, raw hourly weather JSON cache
(`data/raw/openmeteo_hourly_*.json` exact pattern), synthetic JSON,
caches. `.gitignore` = Day 40 list + that one weather-cache pattern;
it must NOT exclude `data/` or any committed CSV. `LICENSE` = Day 40
MIT (code); data licences stated separately. `.pre-commit-config.yaml`
copied verbatim from Day 40. `pyproject.toml` mirrors Day 40 (ruff +
black line-length 88, pytest testpaths, coverage source `src`, mypy
strict-by-default `disallow_untyped_defs = true`).

Per-file responsibilities:
- `src/data_pipeline.py` — fetch (SMARD blocks + 5 Open-Meteo calls,
  retry/backoff, descriptive UA), cache raw weather JSON, aggregate
  Berlin-daily, write raw slim + processed CSVs + `data_source.json`;
  `--offline`/`--use-cache` rebuild from committed raw, byte-identical,
  no `data_source.json` clobber. Deterministic float formatting/sort.
- `src/solar_model.py` — pure domain logic, no I/O/network: CF proxy,
  city yield (PR), realised yield, correlations, design matrices
  (Fourier/trend), OLS, ridge, seasonal-naïve, holdout split, metrics
  (MAE/RMSE/WAPE/R²/bias), winner rule. Fully unit-testable.
- `src/make_charts.py` — reads processed CSVs only, writes exactly
  the 5 PNGs (§6), legible at README width, titles/units/attribution.
- `src/app.py` — Streamlit dashboard (§7), reads processed CSVs only,
  no network, no recomputation that can drift from committed numbers.
- `src/__init__.py` — package marker (mypy canonical `src.*` names;
  fallback bare imports keep `# type: ignore[no-redef]` per AGENTS.md).
- `notebooks/analysis.ipynb` — executed, 0 errors; first code cell
  resolves root from notebook location (`_find_root()` checking for
  `data/processed/daily_solar.csv`), never `Path.cwd()` alone;
  reproduces headline numbers from committed CSVs.
- `README.md` — problem, questions, headline findings (every number
  verified vs committed CSVs), 5 charts + screenshot embedded, data
  sources/licences/attribution, methods summary, caveats, run
  instructions (venv, pipeline live + `--offline`, app, tests).
- `data/README.md` — provenance, window, layout/columns/units, size
  rule, cache/regeneration, licences. `docs/methods_and_caveats.md` —
  CF-proxy definition, PR assumption, timezone trap, feed-in vs
  total production, ERA5 modelled/GHI, unweighted city mean,
  holdout seasonality, what this is not for.
- `outputs/insights_summary.md` — 3–5 findings with numbers,
  implications, limitations, next actions. `test_report.md`,
  checkpoints 3–5, `publisher_handoff.md` — per AGENTS.md handoff
  format (produced / verified numbers / gaps / next first step).

## 6. Charts (exactly 5; 01 + 02 are the roadmap deliverable)

1. `01_daily_generation_cf_proxy.png` — **generation chart:** daily
   GWh + 28-day rolling mean (top), CF-proxy series (bottom, shared x).
2. `02_monthly_yield_by_city.png` — **yield comparison:** monthly
   modelled kWh/kWp by city (5 lines, PR 0.80 labelled).
3. `03_radiation_vs_generation_by_year.png` — daily radiation vs
   generation scatter coloured by year (capacity confound visible).
4. `04_holdout_actual_vs_predicted.png` — test-block actual vs
   seasonal-naïve / OLS / ridge daily GWh; winner + WAPEs annotated.
5. `05_diurnal_profile_by_season.png` — mean hourly MW by Berlin hour
   for winter/spring/summer/autumn (from hourly SMARD).

## 7. Dashboard spec (`src/app.py`)

Wide layout, title + caption stating measured feed-in vs modelled
weather/yield and window. KPI row: mean/peak daily GWh, best city
mean kWh/kWp/day, radiation r, holdout winner + WAPE. Controls:
city multiselect (yield), PR slider 0.70–0.90 default 0.80 (labelled
assumption; rescales modelled yield only), date-range or year filter.
Plotly panels: daily generation + rolling mean; monthly yield by
city; radiation-vs-generation scatter by year; holdout actual vs
predicted + metrics table; correlations + coefficients tables.
Caveat banner (`st.warning`): feed-in excludes self-consumption,
ERA5 modelled, PR assumed, CF is a proxy, not a site/production
estimate. Must render from committed CSVs with no network and no
indexing on un-reset frames (Day 1 `idxmin` lesson).

## 8. Dependencies and venv (frozen)

Python **3.12.3**. Pins exactly Day 40, in both `requirements.txt`
and `src/requirements.txt` (identical files, header updated to Day 41):
`pandas==3.1.1 numpy==2.5.5 matplotlib==3.11.2 plotly==7.1.0
streamlit==1.67.0 requests==2.34.2 pytest==9.2.0 pytest-cov==7.1.0
jupyter==1.1.1 nbformat==5.11.1 scikit-learn==1.9.1 scipy==1.18.1`.
No new dependency; OLS/ridge from scratch. Dev tools pinned once in
portfolio-root `requirements-dev.txt` (ruff 0.17.4, black 26.10.1,
mypy 2.4.1, pytest-cov 7.1.0, pre-commit 4.7.0).
Venv provisioning (as Day 40, verified from its `pyvenv.cfg`):
`/usr/bin/python3 -m venv .venv` inside the day folder (Python
3.12.3, `include-system-site-packages = false`), then
`.venv/bin/pip install -r requirements.txt -r ../../requirements-dev.txt`.
Coder hands off with this venv working; tester installs nothing
("blocked: no venv" if missing); optimizer/publisher reuse it.

## 9. Tests spec

- `tests/conftest.py` — root/path fixtures, tiny synthetic frames
  (in-memory only), committed-CSV loaders.
- `tests/test_solar_model.py` — CF proxy (known P99, warm-up guard,
  no lookahead), yield = radiation × PR, realised yield, Fourier/
  trend design, OLS recovers known coefficients, ridge shrinks and
  matches closed form, seasonal-naïve lag 364, split is chronological
  80/20 with no overlap, metrics on hand-computed values, winner/
  tie rule.
- `tests/test_pipeline.py` — Berlin aggregation incl. DST 23/25-h
  days, radiation sum conversion, daytime-cloud definition, UTC→
  Berlin conversion (summer peak lands 13:00 CEST), null trimming,
  column/schema/units of committed CSVs, window bounds.
- `tests/test_offline.py` — `--offline` rebuild into tmp dir is
  byte-identical to committed processed CSVs; `data_source.json`
  not clobbered; no network calls (monkeypatched/blocked).
- `tests/test_make_charts.py` — exactly 5 PNGs, non-trivial size,
  valid PNG signature; chart functions run on fixture data.
- `tests/test_smoke.py` — app imports, processed CSVs load, KPI
  values finite; dashboard data paths resolve from day root.
No test hits the network; no test edits code to pass.

## 10. Success checklist (§8 gate for publisher)

- [ ] Live fetch once (SMARD 4068 hourly 2023→end + 5 Open-Meteo
      hourly UTC calls); committed raw slim + processed CSVs +
      `data_source.json` provenance (URLs, snapped coords, hashes,
      exact window, `synthetic: false` unless fallback fired and is
      labelled); daily cross-check vs SMARD `day` blocks reported.
- [ ] Committed data <1 MB/file and <5 MB/day total; raw hourly
      weather JSON cache-only/gitignored; `.gitignore` does NOT
      exclude `data/`; no secrets/keys anywhere (none needed).
- [ ] Pipeline live run and `--offline` rebuild byte-identical
      (hashes compared), offline does not clobber `data_source.json`.
- [ ] Headlines answer §2: correlations raw/per-year/per-city, city
      yield ranking + gap at PR 0.80 (0.75/0.85 sensitivity),
      realised yield per year + CF proxy, holdout table 3 models ×
      MAE/RMSE/WAPE/R²/bias, winner by pre-registered WAPE, trend as
      implied %/yr with caveat. Caveats front and centre everywhere.
- [ ] Exactly 5 legible charts (§6) embedded in README; notebook
      executed via nbconvert, 0 error cells, root resolved from
      notebook location.
- [ ] `black --check` + `ruff check` clean; `mypy src tests` clean
      run from inside the day folder; pytest passes from repo root
      AND day folder with `--cov=src --cov-fail-under=30`; single
      pinned coverage figure (2 dp) identical in README, test report,
      checkpoints, root README/CHANGELOG.
- [ ] One metric hand-validated independently from committed CSVs
      (e.g. winner WAPE or one city's mean kWh/kWp), diff ≈ 0,
      recorded in `test_report.md`.
- [ ] Streamlit smoke on fresh port ≥8502 (never 8501): HTTP 200 on
      `/` and `/_stcore/health`, clean log, real full-page screenshot
      `screenshots/dashboard.png` <1 MB, server killed, port verified
      free; port/statuses/size recorded.
- [ ] README renders; every referenced file exists (frozen-tree
      check); every published number verified vs committed CSVs.
- [ ] `python agents/orchestrator.py --day 41 validate` = **11/11**
      from portfolio root.

## 11. Root README / CHANGELOG spec (optimizer prepares, publisher ships)

- Root `README.md` progress table: replace `| 41–60 | … | Planned |`
  with a Day 41 row — `[41](day-41-solar-energy-generation-analyzer/)`
  | Solar Energy Generation Analyzer — SMARD measured PV feed-in vs
  ERA5 weather, window, headline r / city-yield gap / holdout winner
  WAPE, pytest n/n | Energy & Sustainability | ✅ Done (2026-12-18) |
  followed by `| 42–60 | See the roadmap catalog | — | Planned |`.
  Add a "Day 41 headline findings" paragraph mirroring Day 40's
  format (sources/licences, numbers, caveats, tests/coverage).
  **Diff against live root files first** (Day 40 warning: local root
  files were stale/reconstructed) — apply only Day 41 additions,
  keep live wording for Days ≤40 if it differs.
- Root `CHANGELOG.md`: new top entry `## 2026-12-18 — Day 41: Solar
  Energy Generation Analyzer`, one dense paragraph mirroring Day 40:
  sources/window/rows, methods (CF proxy, PR 0.80, holdout), headline
  numbers, caveats, pytest/coverage, black/ruff/mypy, validate 11/11,
  offline byte-identical. Same live-diff rule.

## 12. Staging batches spec (publisher; no push by Stages 2–5)

Parent browser-uploads to `vinodvicki/60-day-data-ai-portfolio` main,
one commit per numbered group in order, repo-relative paths preserved,
binaries first, staged copies sha256-verified byte-identical to the
day folder, `PUSH_PLAN.md` with expected live head + commit messages
(mirror Day 40's 13 groups): 01-charts (5 PNGs) · 02-screenshot ·
03-data-provenance (`data/README.md`, `data_source.json`) ·
04-data-raw (4 SMARD yearly + 1 weather CSV) · 05-data-processed
(9 CSVs) · 06-day-root (README, brief, plan, test_report, checkpoints
1–5, publisher_handoff, pyproject, requirements, .gitignore,
.pre-commit-config, LICENSE) · 07-docs · 08-notebook · 09-insights ·
10-src (6 files) · 11-tests (6 files, message carries pytest +
coverage) · 12-root-readme · 13-changelog. Commit messages:
`Day 41: <group description>` as in Day 40 plan. Frozen-tree check
immediately before staging; verify live page renders after push.
Only the publisher role touches GitHub; this plan authorises no push.
