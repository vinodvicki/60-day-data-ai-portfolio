# Day 32 — Heatwave Risk Analyzer

> **60-Day Data Analytics + AI Portfolio, Day 32.**
> Which US counties face the highest combined heat risk — hot summers *and* socially vulnerable populations — so public-health planners can prioritise cooling interventions?

## Problem

Heat and vulnerability are usually reported separately, so planners cannot see where they overlap. This project combines, at county level for the **contiguous US (CONUS) only**, NOAA summer heat exposure (1995–2024, against a 1961–1990 baseline) with the CDC/ATSDR Social Vulnerability Index 2022 into one transparent, auditable Heat Risk Index (HRI), and maps it so public-health planners can see exactly which counties to prioritise for cooling interventions.

**Headline:** Yuma County, Arizona, is the highest-risk county: **HRI 0.9420** (exposure 0.8862, SVI rank 0.9978, summer mean daily max 105.49 °F). The top 20 are concentrated in Texas (15), Arizona (2), California (2), and New Mexico (1). See `outputs/insights_summary.md` for the full findings.

## Dataset

- **Heat:** NOAA NCEI nClimDiv v1.0.0, county monthly maximum temperature, vintage 20261207 (read live from `procdate.txt` at build time), accessed 2026-12-09. Public domain (CC0-1.0). 413,364 county × year rows parsed; 3,107 CONUS counties.
- **Vulnerability:** CDC/ATSDR Social Vulnerability Index 2022, county layer (ArcGIS FeatureServer, keyless, 2 paged queries). 3,144 counties fetched.
- **Join:** 5-digit FIPS; **3,098 counties joined**. 35 non-CONUS SVI counties (AK, HI) dropped; 9 heat counties and 11 SVI counties unmatched (Connecticut planning regions, DC, Lexington City VA, one extra nClimDiv Maryland code) — see `data/README.md`.
- **Geometry:** Plotly county GeoJSON (matplotlib polygons; no GeoPandas). Oglala Lakota County, SD (46102) has no polygon and is not drawn on the map.
- Full provenance, row counts, and the fetch record: `data/README.md` and `data/data_source.json`.

## Tools

Python 3.12.3; pandas 3.1.1, numpy 2.5.5, matplotlib 3.11.2, plotly 7.1.0 (pinned for stack consistency; no chart imports it), streamlit 1.67.0, requests 2.34.2. Dev tooling (ruff 0.17.4, black 26.10.1, mypy 2.4.1, pytest-cov 7.1.0) is pinned in the portfolio-root `requirements-dev.txt`. No geopandas, no scipy, no scikit-learn.

## Method

Descriptive only — no predictive model, no forecast.

- **Exposure Score** = equal-weight (0.25 each) mean of four min–max normalised components across the 3,098 joined counties: summer (Jun–Aug) mean daily max 1995–2024, warming anomaly vs 1961–1990, hot-months proxy count, summer tmax trend (°F/decade, OLS).
- **Heat Risk Index: HRI = 0.5 × Exposure Score + 0.5 × RPL_THEMES** (SVI overall rank). Both components are shown alongside the index in every table and chart.
- **Priority tiers** are HRI quintiles: Very high (HRI ≥ 0.6447), High (0.5070–0.6447), Moderate (0.3912–0.5070), Low (0.2797–0.3912), Very low (< 0.2797). Cut points are computed from the data and recorded in `data/data_source.json`.
- **Hot-months proxy:** count of May–Sep months 1995–2024 whose monthly mean tmax is ≥ 90 °F (max 150). This is a **monthly-mean proxy, NOT a count of days ≥ 90 °F** — monthly nClimDiv means cannot yield daily counts.
- The index is computed from the published (rounded) component values, so it reproduces exactly from the CSVs — verified in `notebooks/analysis.ipynb` (max difference 0.0).

## Key insights

- **515 counties (16.6%) are high–high** (hot and vulnerable); 143 hot but resilient; 1,030 mild but vulnerable; 1,410 low–low. Exposure and vulnerability correlate only moderately (r = 0.469).
- CONUS summers warmed **+0.42 °F/decade** (1995: 85.58 °F → 2024: 86.47 °F); mean anomaly vs 1961–1990 is **+0.75 °F**; 2,837 of 3,098 counties are warming.
- The Very-high tier averages 91.20 °F summers vs 81.76 °F for the Very-low tier (gap 9.44 °F). In the Very-high tier, socioeconomic status (0.8527) and minority status (0.8317) are the dominant vulnerability themes; the top-20 counties average 81.90% minority residents vs 24.90% overall.
- Full findings + one recommendation: `outputs/insights_summary.md`.

## Visuals

![Heat Risk Index by county](outputs/charts/01_priority_map.png)

![Exposure vs vulnerability](outputs/charts/02_exposure_vs_vulnerability.png)

![Top 20 priority counties](outputs/charts/03_top20_priority.png)

![Summer trend](outputs/charts/04_summer_trend.png)

![Vulnerability themes](outputs/charts/05_vulnerability_themes.png)

![Dashboard](screenshots/dashboard.png)

## Sample outputs

Top 5 priority counties (from `data/processed/top20_priority.csv`):

| County | State | HRI | Exposure | SVI (RPL_THEMES) | Summer mean max (°F) |
|---|---|---|---|---|---|
| Yuma County | AZ | 0.9420 | 0.8862 | 0.9978 | 105.49 |
| Imperial County | CA | 0.9206 | 0.8477 | 0.9936 | 106.15 |
| Zapata County | TX | 0.8939 | 0.7910 | 0.9968 | 99.19 |
| Dimmit County | TX | 0.8895 | 0.7796 | 0.9994 | 98.50 |
| Maverick County | TX | 0.8882 | 0.7864 | 0.9901 | 98.12 |

## How to run

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Live build (downloads NOAA + SVI + GeoJSON, ~85 MB into data/raw/, git-ignored)
python src/data_pipeline.py

# Offline rebuild from the committed processed CSVs (no network)
python src/data_pipeline.py --offline

# Labelled synthetic fallback (seed 42, 100 counties) — testing only
python src/data_pipeline.py --synthetic

# Charts + dashboard
python src/make_charts.py
streamlit run src/app.py

# Tests (coverage threshold 30; measured coverage 69.39%, 41 tests passing)
pytest --cov=src --cov-fail-under=30
```

## Limitations

- **Hot-months proxy, NOT days ≥ 90 °F** (see Method). True daily hot-day counts would need GHCN-Daily station data.
- **CONUS only.** Alaska and Hawaii are excluded; see Dataset for the join mismatches.
- **Descriptive index, not a forecast.** The HRI ranks combined exposure + vulnerability; it does not predict deaths, hospitalisations, or future heat.
- **Normalisation is sample-dependent** — the min/max actually used are in `data/data_source.json`.
- Oglala Lakota County, SD (46102) is missing from the county GeoJSON and is not drawn on the map (it is in the tables).

## Attribution

- Heat: NOAA National Centers for Environmental Information (NCEI), nClimDiv v1.0.0.
- Vulnerability: Centers for Disease Control and Prevention / Agency for Toxic Substances and Disease Registry / Geospatial Research, Analysis, and Services Program. CDC/ATSDR Social Vulnerability Index 2022 Database U.S.

## License

MIT — see [LICENSE](LICENSE). Copyright (c) 2026 Victor.
