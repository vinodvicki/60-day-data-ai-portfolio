# Day 41 — Research brief (Stage 1 Researcher, 2026-12-18)

Roadmap entry (exact): **DAY 41 | Solar Energy Generation Analyzer** —
"Estimate relationships among sun exposure, weather, and generation using
appropriate open datasets. GitHub deliverable: Solar yield comparison and
generation chart." Energy & Sustainability.

All work original; endpoints below verified once by small probes on
2026-12-18 (no full fetch — that is the coder's job). Later roles copy
these verbatim, never re-search (AGENTS.md token rule).

## Sources chosen (both real, no key)

### 1. SMARD (Bundesnetzagentur) — measured German PV feed-in, filter 4068

- Filter **4068** = realised generation, Photovoltaik, region **DE**
  (cross-checked in two independent listings, then verified live below;
  filter 125 is the PV *forecast* — do not use, it would be circular).
  This is grid feed-in: behind-the-meter self-consumption is not in it,
  so it understates total PV production — state this, never call it
  "total solar production" without the feed-in qualifier.
- Licence **CC BY 4.0**, attribution "Bundesnetzagentur | SMARD.de".
  Code MIT; data keeps its own licence. No key, no registration, no
  published rate limit: sequential requests, descriptive User-Agent,
  retry with backoff, cache, `--offline` thereafter.
- URL pattern (copy verbatim; `{res}` ∈ `quarterhour|hour|day`):
  - Index: `https://www.smard.de/app/chart_data/4068/DE/index_{res}.json`
    → `{"timestamps": [epoch_ms, ...]}` block starts.
  - Block: `https://www.smard.de/app/chart_data/4068/DE/4068_DE_{res}_{ts}.json`
    → `{"series": [[epoch_ms, value], ...]}`.
- Probe results 2026-12-18:
  - `index_hour` and `index_quarterhour`: HTTP 200, 625 weekly blocks,
    2014-12-28T23:00Z → 2026-12-13T23:00Z.
  - `index_day`: HTTP 200, only 12 blocks — **day resolution is yearly
    blocks** (2014-12-31T23:00Z → 2025-12-31T23:00Z), 365 daily points
    in the 2025 block, values 9,092.5–477,677.25 (MWh/day; max ≈ 478
    GWh on a summer day — right magnitude).
  - Hour block starting 2025-06-15T22:00Z (= 2025-06-16 00:00 Berlin):
    HTTP 200, 168 points, all non-null, 52.75–52,132.25 MWh/h, peak
    52.1 GW mean power. Night floor ≈ 53 MWh/h (small metering noise,
    not exactly 0 — do not "clean" it to zero silently; clip only for
    display if labelled).
  - Latest hour block (2026-12-13T23:00Z): 168 points, only 110
    non-null — the newest block contains future `null` hours. Trim to
    the last complete Europe/Berlin day, drop nulls (same trap as Day 40).
- Units/semantics: value = **MWh generated in that interval** (hourly:
  numerically = mean MW that hour; daily: MWh that Berlin day).
  Timestamps are epoch ms (UTC), interval start. Calendar aggregation
  in **Europe/Berlin**; DST days have 23/25 local hours — keep, count
  in an `hours` column, never pad.
- Recommendation: fetch **hour** resolution (needed for the capacity
  proxy and diurnal chart below; ~156 weekly blocks for 3 years, each
  ~4 KB) and aggregate to daily yourself; optionally cross-check 2–3
  daily totals against the `day` yearly blocks (3 extra requests) and
  report any mismatch > 0.1% instead of hiding it.

### 2. Open-Meteo archive (ERA5 reanalysis) — weather at 5 German cities

- Endpoint (copy verbatim, one call per city, hourly):
  `https://archive-api.open-meteo.com/v1/archive?latitude={lat}&longitude={lon}&start_date={YYYY-MM-DD}&end_date={YYYY-MM-DD}&hourly=shortwave_radiation,cloud_cover,temperature_2m&timezone=UTC`
- Cities (N/E/W/central/S spread; coordinates as given, API snaps to
  its grid and returns the snapped lat/lon — record those):
  Hamburg 53.551,9.993 · Berlin 52.520,13.405 · Cologne 50.938,6.960 ·
  Frankfurt 50.110,8.682 · Munich 48.137,11.575.
- Probe 2026-12-18 (Munich, 2025-06-15→17, hourly+daily in one call):
  HTTP 200, 2,982 bytes, 72 hourly rows, snapped to 48.119507,11.55,
  elevation 524 m. `hourly_units`: shortwave_radiation **W/m²**
  (preceding-hour mean), cloud_cover **%**, temperature_2m **°C**
  (instant). Radiation 0–807 W/m², cloud 0–100%, temp 13.6–31.0 °C.
  Daily variables also exist (`shortwave_radiation_sum` MJ/m²,
  `temperature_2m_mean` °C, `cloud_cover_mean` %) — fallback only, see
  timezone trap.
- **Timezone trap, verified live:** `timezone=Europe/Berlin` returned
  `utc_offset_seconds: 3600` in June (fixed standard time, no DST):
  the 805 W/m² peak labelled 11:00 UTC became 12:00 "Berlin" instead
  of the true 13:00 CEST. Therefore **always request `timezone=UTC`**,
  convert to Europe/Berlin in pandas, and aggregate daily values
  yourself. Do not use the API's daily aggregates for the primary
  series (their day boundary inherits the same 1-hour summer shift).
- Nature of data: ERA5 **reanalysis — modelled**, grid-cell (~0.25°),
  not station observations and not panel-plane irradiance
  (shortwave_radiation is global horizontal irradiance, GHI). Label
  it "modelled weather (ERA5 via Open-Meteo)" everywhere.
- Licence/terms: data **CC BY 4.0** with attribution to Open-Meteo;
  free API is **non-commercial use**, no key; limits <600 calls/min,
  5,000/hour, 10,000/day (long/multi-variable requests count as
  several calls — 5 city calls is still trivial). ERA5 lags real time
  by ~5 days, so the weather end date binds the analysis window.

### Alternatives checked and rejected

- **EIA API v2**: needs a registered key (Day 40 probe: HTTP 403
  `API_KEY_MISSING`). Avoid — do not re-probe.
- **ENTSO-E Transparency**: needs a personal security token. Rejected.
- **PVGIS / pure yield modelling**: no measured generation; kept only
  as the labelled fallback (below), never as the headline.
- SMARD installed-capacity series exists on the website (PV ≈ 86 GW
  by early 2025) but no chart_data filter id was verified in this lean
  pass; do not guess one. The capacity proxy below replaces it.

## Design recommendation (planner: freeze or explicitly override)

- **Window:** 2024-01-01 → last complete Berlin day present in *both*
  sources (expect ≈2026-12-11 given the ERA5 lag; coder freezes the
  exact end in `data_source.json`). ≈1,075 daily rows. Longer windows
  worsen the capacity confound; shorter ones lose seasonal coverage.
- **Capacity-growth confound (the central trap):** German PV capacity
  grows ~15 GW/yr on an ~80–90 GW base, so raw generation trends up
  ~15%/yr even in identical weather. Restricting the window alone is
  not enough. Primary handling, both pre-registered:
  1. **Capacity-factor proxy:** `cf_proxy_day = daily_MWh /
     (24 × P99 of hourly MWh over the trailing 365 days ending that
     day, min 180 days of history)`. No lookahead, no external
     capacity series needed; label it a proxy (P99 hourly output is
     weather-dependent and below nameplate), never "the capacity
     factor" unqualified. First year has no full trailing window —
     either start the proxy 2025-01-01 or fetch SMARD hourly from
     2023-01-01 as warm-up only (recommended; weather fetch unchanged).
  2. **Trend term in regression:** linear `days_since_start` (and/or
     log-generation target) so the weather coefficients are estimated
     net of fleet growth; report the trend as "%/yr implied fleet
     growth" with the caveat that it also absorbs curtailment,
     self-consumption share and efficiency drift.
  Sensitivity (cheap, do it): scatter daily generation vs radiation
  coloured by year — the upward year shift *is* the confound, shown
  honestly rather than hidden.
- **Station-vs-fleet mismatch:** national feed-in vs 5 city grid
  cells. Primary weather series = simple mean of the 5 cities
  (radiation, cloud, temp); per-city series retained for the yield
  comparison and per-city correlations. State the limitation: the PV
  fleet is concentrated in the south/east, so an unweighted city mean
  is a proxy, not fleet-weighted irradiance; do not invent weights
  without a sourced capacity-by-region table.
- **Daily aggregation (from hourly, Berlin days):** generation
  GWh/day + peak hourly MW + `hours`; per city and 5-city mean:
  radiation sum kWh/m²/day (= Σ hourly W/m² / 1000, since each value
  is a preceding-hour mean), daytime (radiation > 0) mean cloud %,
  mean temp °C. Daily grain is the analysis grain; hourly is kept
  only for the diurnal-profile chart and the CF proxy.
- **Yield comparison (roadmap deliverable), two distinct quantities —
  never conflate them:**
  1. *Modelled specific yield per city:* `kWh_per_kWp_day =
     radiation_kWh_m2_day × PR`, performance ratio **PR = 0.80**
     assumed and labelled as an assumption (sensitivity 0.75/0.85 in
     text). Compare cities by month and year. This is a weather-only
     comparison; no city-level measured generation exists in SMARD DE.
  2. *Realised national yield:* regression slope / ratio of daily
     generation (GWh) per unit 5-city radiation (kWh/m²), reported
     per year to expose fleet growth, plus the CF-proxy series.
- **Regression + holdout:** chronological split, train first 80%,
  test last 20% (state that the test block is seasonally narrow —
  roughly mid-2026 into winter — so metrics are not annual-average
  skill). Models, all from scratch with numpy (no new deps):
  (a) seasonal naïve: generation 364 days earlier (same weekday,
  prior year) — expect it to *under*-predict because of fleet growth,
  which is itself a finding; (b) radiation-only OLS;
  (c) full ridge: radiation + daytime cloud + temp + trend +
  annual Fourier (K=2). Expect cloud's coefficient to shrink toward
  zero once radiation is included (collinearity) and temp's to be
  small/negative (panel efficiency vs summer correlation) — report
  signs as estimated, do not force a story. Metrics on test:
  MAE, RMSE, WAPE, R² for daily GWh; winner by WAPE, pre-registered
  here; losers published too. Also report Pearson r of daily
  generation vs radiation/cloud/temp, raw and detrended (per-year),
  so "relationships" are answered even if regression skill is modest.
- **Charts (deliverable):** (1) generation chart — daily GWh + 28-day
  rolling mean, with CF-proxy panel; (2) yield comparison — monthly
  modelled kWh/kWp by city; (3) radiation-vs-generation scatter
  coloured by year; (4) holdout actual-vs-predicted. ≥2 required by
  the validator; these four map 1:1 to the roadmap sentence.
- **Data size (<1 MB/file, <5 MB/day):** raw hourly weather JSON is
  ~1.1 MB/city for 3 years — over the per-file limit, so raw hourly
  JSONs are cache-only (`.gitignore`d, regenerable from the URLs
  above); commit the slim daily CSVs (generation+weather ≈ 1,075 rows,
  well under 1 MB), the SMARD daily/peak aggregates, and
  `data_source.json` with exact URLs, fetch date, snapped
  coordinates, row counts and SHA-256 of the raw caches.
  `--offline` must run from the committed daily CSVs.
- **Fallbacks (in order):** (i) SMARD hourly fails → SMARD `day`
  yearly blocks for generation (lose CF proxy + diurnal chart; use
  per-year P99 of *daily* generation as the normaliser and say so);
  (ii) Open-Meteo hourly fails → daily variables in one multi-location
  call (`latitude=53.551,52.520,50.938,50.110,48.137&longitude=
  9.993,13.405,6.960,8.682,11.575&daily=shortwave_radiation_sum,
  temperature_2m_mean,cloud_cover_mean&timezone=Europe/Berlin` —
  verified shape 2026-12-18: returns a JSON list, one object per
  location; convert MJ/m² ÷ 3.6 = kWh/m²; disclose the 1-hour summer
  day-boundary shift); (iii) both fail → multi-city Open-Meteo yield
  model only (PR 0.80), labelled modelled, no measured-generation
  claim; (iv) synthetic (seed 42, `data_source.json` labelled) only
  if everything fails, never overwriting real data.

## Handoff to planner

Exact endpoints/params/definitions above; reuse, do not re-search.
First step: freeze the file tree and §8 success checklist in `plan.md`,
deciding explicitly: warm-up year for the CF proxy (recommended yes),
chart list, and committed-CSV layout within the size rule.
