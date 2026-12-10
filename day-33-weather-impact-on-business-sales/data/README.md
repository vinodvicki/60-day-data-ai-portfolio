# Data provenance — Day 33 Weather Impact On Business Sales

## Source

- **Weather — NOAA NCEI nClimDiv v1.0.0, state monthly files.**
  Base URL: `https://www.ncei.noaa.gov/monitoring-content/data/us/climdiv/monthly/current/`
  (the old `pub/data/cirs/climdiv/` base now returns HTTP 301 to this
  location). Vintage pointer `procdate.txt` read live at build time:
  `20261207`. Files: `climdiv-tmaxst-v1.0.0-20261207`,
  `climdiv-pcpnst-v1.0.0-20261207`, `climdiv-tmpcst-v1.0.0-20261207`
  (context check only), `climdiv-norm-tmaxst-v1.0.0-20261207`,
  `climdiv-norm-pcpnst-v1.0.0-20261207` (1991–2020 normals, period code
  0010 per the normals readme). Each state file: HTTP 200, 1,255,380
  bytes, 12,810 rows. Keyless bulk download; US federal work, public
  domain (CC0-1.0).
- **National sales — RSXFS via FRED.**
  `https://fred.stlouisfed.org/graph/fredgraph.csv?id=RSXFS`, keyless,
  HTTP 200, 7,547 bytes, 418 monthly observations, 1992-01-01 to
  2026-10-01. Advance Retail Sales: Retail and Food Services, millions
  of dollars, seasonally adjusted. Source: U.S. Census Bureau, Advance
  Monthly Retail Trade Survey.
- **California sales — MSRS via FRED.**
  `https://fred.stlouisfed.org/graph/fredgraph.csv?id=MSRSCATOTAL` (and
  `MSRSCA445`, `MSRSCA448`), keyless, HTTP 200, 92 monthly observations
  each, 2019-01-01 to 2026-08-01. Values are YoY % changes, not dollar
  levels. Source: U.S. Census Bureau, Monthly State Retail Sales
  (experimental product).
- **Access date:** 2026-12-10. No keys, no accounts, no credentials.

## Fetch outcome

Live fetch succeeded on the first attempt for all nine downloads
(5 nClimDiv + 4 FRED). No fallback was used (`fallback_route: "live"`,
`synthetic: false`). Normals files were verified from the directory
listing at build time (`climdiv-norm-tmaxst-v1.0.0-20261207`,
`climdiv-norm-pcpnst-v1.0.0-20261207`); the normals format was confirmed
against the official normals readme — the year field is a period code
and 0010 means 1991–2020. If a normals file had been missing, the
pipeline falls back to the analysis-window calendar-month mean and
records that choice in `data_source.json`; the fallback was not needed.

## Row counts and coverage

- nClimDiv rows parsed per file (all elements verified single-element):
  tmax 12,810, pcpn 12,810, tmpc 12,810 (context check only).
- Areas kept: 110 (CONUS national) and 004 (California) only.
- `weather_monthly.csv`: 3,168 rows — both areas, monthly, 1895–2026,
  with tmax, pcpn, tmax anomaly, pcpn anomaly, YoY tmax change, YoY
  pcpn change.
- FRED rows fetched: RSXFS 418, MSRSCATOTAL 92, MSRSCA445 92,
  MSRSCA448 92.
- `sales_monthly.csv`: 694 rows (one per series × month).
- **National pair:** 417 months, 1992-02 – 2026-10. The brief's "406
  months" is the YoY window (1993-01 – 2026-10); the primary MoM
  analysis uses 417 months (all RSXFS months except the first, which has
  no MoM %). `months_dropped: ["1992-01"]` — no MoM % exists for the
  first RSXFS month. November 2026 weather has no matching sales yet
  (RSXFS ends Oct 2026).
- **California pair:** 92 months, 2019-01 – 2026-08. Nothing dropped.
  MSRSCA448 (clothing) has 7 genuinely missing values in the FRED
  series (2020-05, 2020-08, 2021-04, 2021-05, 2021-07, 2021-08,
  2021-09 — all pandemic months), so its full-window n is 85, not 92;
  ex-pandemic n is 68 for all three MSRS series.
- `association_summary.csv`: 98 rows (80 correlation rows + 16 flag rows
  + 2 decision rows). `extreme_months.csv`: 60 rows.
  `subsector_correlations.csv`: 12 rows. `baseline_benchmark.csv`: 2 rows.
- **Normals reference:** 1991–2020, from the `climdiv-norm-*st` files.
- **Pandemic window:** 2020-01 – 2021-12, flagged in both pairs; every
  headline figure is reported full-window and ex-pandemic.

## Seasonality handling

- **National:** RSXFS is seasonally adjusted, so the primary measure is
  RSXFS month-on-month % change against the weather anomaly (monthly
  value minus its 1991–2020 normal). No correlation is computed on raw
  sales levels (they trend upward over 34 years).
- **California:** MSRS is YoY % and not seasonally adjusted, so the
  primary matching weather variable is the year-over-year change in the
  same weather variable; the anomaly vs normal is the robustness check.
  As a further robustness check, correlations are also computed on
  year-over-year changes for both pairs.
- **No pooling:** the two pairs answer different questions and are never
  combined into one number.

## Commit rule for data files

- Small raw data IS committed: files under 1 MB each (under 5 MB per day
  folder) are part of the deliverable — `.gitignore` must NOT exclude
  `data/`.
- **Raw-data decision (§3.5 of the plan):** the five nClimDiv state files
  (~1.25 MB each) are a git-ignored local build cache
  (`data/raw/climdiv-*`), re-downloaded at build time. The extracted
  national + California weather subset is committed as
  `data/processed/weather_monthly.csv` (136,899 bytes) and the four small
  FRED CSVs are committed under `data/raw/` (7,547 + 1,455 + 1,434 +
  1,445 = 11,881 bytes). Total committed data: ~230 KB (processed
  217,564 + raw 11,881), under the 1 MB budget — no orchestrator
  exemption is needed.
- Synthetic fallback output (`data/raw/*_synthetic.json`) is
  git-ignored and must never overwrite a live raw file.

## Non-use notes (probe evidence from the research brief)

- **Census API:** not used — key-gated (keyless probe returns HTTP 302).
  No population denominator is needed: sales are YoY % (California) or
  SA levels (national) and weather is area-averaged.
- **EPA AirData:** not used — suggested in the roadmap, not needed for a
  temperature/precipitation vs sales analysis.
- **NOAA CDO API:** not used — token-gated (400 without a token);
  nClimDiv covers the need keyless.
- **GHCN-Daily:** not used — documented S3 paths 404; monthly grain is
  what monthly sales need.
- **Climate at a Glance national CSV:** not used — returns one value per
  year, not a monthly series.
- **Census MRTS current PDF (guessed path):** 404 — the live Census docs
  are the MSRS overview/technical-documentation PDFs.

## Caveats

- **MSRS is an experimental blended Census product** (Monthly Retail
  Trade Survey data + administrative data + third-party point-of-sale
  data), not a direct survey estimate. It is not adjusted for seasonal
  variation, trading-day differences, moving holidays or price changes,
  and is published ~3 months after month's end. Its synthetic-estimator
  component assumes a strong relationship between retail sales and
  payroll, so state seasonal patterns are not fully reflected.
- **RSXFS advance estimates get revised** in following months (superseded
  by the larger Monthly Retail Trade Survey).

## Synthetic fallback (not used in this build)

Seed 42, California pair only, 2019-01 – 2026-08 (92 months): tmax
anomaly ~ normal(0, 2.5 °F), pcpn anomaly ~ normal(0, 1.0 in), sales YoY %
= 2.0 + 0.8 × tmax anomaly + noise normal(0, 2.0), clipped to −15…+15%.
The national pair is never synthesised. If used, `data_source.json`
records `synthetic: true, seed: 42` and the README, dashboard and
notebook carry a visible SYNTHETIC banner.

## Open-Meteo fallback (not used in this build)

If nClimDiv is unreachable after 3 retries, the Open-Meteo Archive API
(keyless) may supply a city-level (Los Angeles) daily series aggregated
to monthly. That changes the grain: the national pair is dropped, the
California pair is rebuilt at city-monthly level, and the weather is
labelled a single-city proxy, not the state average. Real weather first;
synthetic only if both live sources fail.

## Offline rebuild limit

`python src/data_pipeline.py --offline` rebuilds all processed files
from the committed `data/raw/fred_*.csv` +
`data/processed/weather_monthly.csv` with no network. It does NOT
re-download nClimDiv/FRED and does NOT re-parse the raw fixed-width
files: it reads the committed weather subset (which already carries the
resolved anomaly columns — the 1991–2020 normals are read from
`weather_monthly.csv`, not re-derived offline) and recomputes the joins,
correlations, lags, flags, subsector contrast and baseline benchmark.
Offline rebuilds reproduce the processed files byte-identically and do
NOT touch `data_source.json` (it records the fetch; a rebuild is not a
fetch).

## Manual validation (one metric, by hand)

California July 2026 tmax anomaly, recomputed from the raw source files
(not from the pipeline): raw July 2026 tmax for area 004 is 92.00 °F
(`climdiv-tmaxst-v1.0.0-20261207`, row `0040272026`); the 1991–2020
normal for July is 90.90 °F (`climdiv-norm-tmaxst-v1.0.0-20261207`, row
`0040270010`, period code 0010 = 1991–2020). Hand anomaly = 92.00 − 90.90
= **+1.10 °F**. Stored value in `data/processed/weather_monthly.csv`:
**+1.10 °F**. **Diff = 0.0.**

## Versions used for this build

Python 3.12.3; pandas 3.1.1; numpy 2.5.5; matplotlib 3.11.2;
streamlit 1.67.0; requests 2.34.2; pytest 9.2.0; pytest-cov 7.1.0.
