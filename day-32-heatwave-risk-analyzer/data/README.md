# Data provenance — Day 32 Heatwave Risk Analyzer

## Source

- **Heat — NOAA NCEI nClimDiv v1.0.0, county monthly maximum temperature.**
  Base URL `https://www.ncei.noaa.gov/pub/data/cirs/climdiv/` (301-redirects to the
  current `monitoring-content/data/us/climdiv/monthly/current/` location; the
  pipeline follows the redirect). Vintage pointer `procdate.txt` read live at
  build time: contents `20261207`. Files downloaded:
  `climdiv-tmaxcy-v1.0.0-20261207` (40,923,036 bytes) and
  `climdiv-tmpccy-v1.0.0-20261207` (same size). Keyless, public domain (CC0-1.0).
  Fixed-width text, one row per county × year; element 27 = max temp, 02 = mean
  temp; missing = −99.90. Windows: recent **1995–2024**, baseline **1961–1990**.
- **Vulnerability — CDC/ATSDR Social Vulnerability Index 2022, county layer.**
  ArcGIS FeatureServer (keyless):
  `https://onemap.cdc.gov/OneMapServices/rest/services/SVI/CDC_ATSDR_Social_Vulnerability_Index_2022_USA/FeatureServer/1/query`,
  two paged queries (`resultOffset` 0 and 2000, `returnGeometry=false`). Source
  data: ACS 2018–2022, 16 social factors in 4 themes. CDC public data, free to
  use with citation.
- **Geometry — Plotly county GeoJSON:**
  `https://raw.githubusercontent.com/plotly/datasets/master/geojson-counties-fips.json`
  (~3.2 MB, 3,221 features, keyed by 5-digit FIPS `id`). Drawn with matplotlib
  polygons only. If the GeoJSON cache is missing at chart time, chart 01
  degrades to a labelled state tile-grid cartogram (layout in `plan.md` §6).
- **Access date:** 2026-12-09. No credentials anywhere; no API key is used.

## Fetch outcome

Live build succeeded on the first attempt set (6 requests, 0 failed, 52.9 s).
`data_source.json` is the fetch record: source, URLs, procdate, access date,
windows, measured row counts, join counts, normalisation min/max, HRI quintile
cut points, `synthetic: false`, `seed: null`, attribution, fetch mode/requests/
retries/duration.

## Row counts and coverage

| Step | Count |
|---|---|
| nClimDiv tmax rows parsed (element 27) | 413,364 |
| nClimDiv tmpc rows parsed (element 02, sanity check only) | 413,364 |
| Heat counties (all, incl. AK + HI) | 3,142 |
| Heat counties, CONUS scope | 3,107 |
| Non-CONUS heat counties excluded (AK 30 + HI 5) | 35 |
| SVI counties fetched | 3,144 |
| Non-CONUS SVI counties dropped at the join (AK, HI) | 35 |
| Counties joined (master table) | 3,098 |
| Incomplete cases dropped (missing component) | 0 |
| Unmatched heat counties | 9 |
| Unmatched SVI counties | 11 |

**Unmatched heat (9):** Connecticut's 8 historic counties (09001–09015 — SVI 2022
uses 9 planning regions instead) and nClimDiv code 24511 (an extra Maryland
code with no SVI counterpart; Baltimore City itself is 24510 and matches).

**Unmatched SVI (11):** Connecticut's 9 planning regions (09110–09190), the
District of Columbia (11001 — nClimDiv has no DC record), and Lexington City,
VA (51678 — no nClimDiv record).

**Connecticut** therefore has no joined counties, so `state_summary.csv` has 47
rows (48 CONUS states minus CT).

**One county missing from the map:** Oglala Lakota County, SD (46102) has no
polygon in the Plotly county GeoJSON (which still carries the old Shannon County
code 46113), so chart 01 draws 3,097 of 3,098 counties and says so in its
footnote. The county is present in every table.

## A correction to the research brief (measured at build time)

The brief (§1a) says the nClimDiv FIPS key is "state code + county code".
That is only half right: the **county code (chars 3–5) is the FIPS county
code**, but the **state code (chars 1–2) is nClimDiv's own sequential
numbering** (01 Alabama … 48 Wyoming, 49 Hawaii, 50 Alaska — see
`county-readme.txt`, STATE CODE TABLE), *not* the FIPS state code. Joining
on the raw key silently mismatches most counties (first live run: only 1,595
of 3,142 joined, with Alaska SVI rows colliding with Arizona heat rows).
The pipeline maps the state part through the documented table
(`NCLIMDIV_TO_FIPS_STATE` in `src/data_pipeline.py`) and the corrected join
matches 3,098 counties. The brief also says nClimDiv is CONUS-only; the file
actually ships Hawaii (49) and Alaska (50) too — 35 counties, excluded here
because the analysis scope is CONUS-only.

## The hot-months proxy

Hot months = count of May–Sep months in 1995–2024 whose monthly mean tmax is
≥ 90 °F (max 150; observed max 146). This is a **monthly-mean proxy, NOT a
count of days ≥ 90 °F** — monthly nClimDiv means cannot yield daily counts.
The wording appears on every surface (charts, README, dashboard, notebook,
insights).

## Sources NOT used (with the probe evidence from the research brief)

- **GHCN-Daily (true days ≥ 90 °F):** station-level, heavier build, and the
  verified S3 mirror ends at 2022 (`2023.csv.gz` / `2024.csv.gz` return 404).
  Rejected by the plan; the proxy ships instead.
- **CDC EPHT Tracking API (measure 423, annual extreme-heat days):** the data
  endpoint returns HTTP 200 with body `code: 429, "Request limit exceeded. To
  increase your limit, request an API token"`. Token-gated; no account was
  created for this day. Not retried in the build.
- **Census API (ACS 2023/2022):** keyless calls redirect to the "Missing Key"
  page (HTTP 302). Key-gated; SVI already embeds the needed ACS variables.

## Committed data files

| File | Rows | Size |
|---|---|---|
| `data/processed/heat_exposure.csv` | 3,107 | 168 KB |
| `data/processed/vulnerability.csv` | 3,144 | 301 KB |
| `data/processed/county_risk.csv` (master) | 3,098 | 456 KB |
| `data/processed/summer_tmax_annual.csv` | 93,210 | 1.74 MB |
| `data/processed/top20_priority.csv` | 20 | 1.3 KB |
| `data/processed/state_summary.csv` | 47 | 3.7 KB |
| `data/processed/county_centroids.csv` | 3,221 | 74 KB |
| **Total** | | **≈ 2.7 MB** (budget < ~4 MB) |

Floats are rounded to 2 dp, except percentile ranks, exposure score and HRI
(4 dp). The index is computed from the published (rounded) component values,
so it reproduces exactly from the CSVs (verified in the notebook).

## Commit rule for data files

Small processed data IS committed (under 5 MB per day folder). The raw cache
is git-ignored and re-downloaded at build time: `data/raw/*` — the two
~41 MB nClimDiv files, the ~3.2 MB GeoJSON, and any `*_synthetic.csv`
fallback output. `.gitignore` does NOT exclude `data/` itself.

## Synthetic fallback

If a live download fails after 3 retries, the pipeline switches to a labelled
synthetic dataset: seed 42, 100 counties, FIPS 99001–99100, state XX, lat/lon
uniform over the CONUS bbox (25–49 °N, −125 to −67 °W). Synthetic output goes
to `data/raw/*_synthetic.csv` (git-ignored) and `data_source.json` records
`synthetic: true, seed: 42`; the README, dashboard and notebook carry a
"SYNTHETIC — live NOAA/CDC feeds unavailable" banner. Synthetic output never
overwrites a live raw file. Not used in this build (live fetch succeeded).

## Offline rebuild

`python src/data_pipeline.py --offline` rebuilds all seven processed CSVs from
the committed `data/processed/*.csv` with no network: it recomputes the join,
exposure score, HRI, tiers, top-20 and state summary. Verified byte-identical
to the live run for all seven files (offline does not rewrite
`data_source.json`). Limit: the 1961–1990 baseline is read from
`heat_exposure.csv`, not re-derived. The offline trend check (trend recomputed
from the committed annual series vs the stored trend) has max difference
0.0067 °F/decade — rounding of the published 2-dp annual values.

## Manual validation (one metric, by hand)

**Yuma County, AZ (FIPS 04027)** — recomputed independently from the raw
nClimDiv file with `awk` (no pipeline code), key `02027` (nClimDiv state 02 =
Arizona, county 027):

| Metric | awk from raw file | Published CSV | Diff |
|---|---|---|---|
| Summer mean tmax 1995–2024 (30 years) | 105.4911 °F | 105.49 °F | 0.00 |
| Baseline summer mean 1961–1990 (30 years) | 103.0500 °F | 103.05 °F | 0.00 |
| Warming anomaly | 2.4411 °F | 2.44 °F | 0.00 |
| Hot months (proxy, of 150) | 144 | 144 | 0 |

Then the HRI was recomputed by hand in plain Python from the published
components and the recorded normalisation min/max
(summer 63.50–106.15 °F, anomaly −1.72–+3.26 °F, hot months 0–146,
trend −0.84–+1.76 °F/decade): normalised components 0.9845 / 0.8353 /
0.9863 / 0.7385 → exposure 0.8862 → **HRI 0.9420, diff 0.00** vs the
published 0.9420. (Yuma's trend is +1.08 °F/decade; its RPL_THEMES is 0.9978.)

## Versions used for this build

Python 3.12.3; pandas 3.1.1, numpy 2.5.5, matplotlib 3.11.2, streamlit 1.67.0,
requests 2.34.2 (see `requirements.txt`). nClimDiv vintage 20261207; SVI 2022.
