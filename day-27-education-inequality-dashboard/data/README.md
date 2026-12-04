# Data provenance — Day 27 Education Inequality Dashboard

## Source

- Provider: Urban Institute Education Data Portal, base
  `https://educationdata.urban.org/api/v1/` — **no key required**.
  Docs: `https://educationdata.urban.org/documentation/`.
- Endpoints (district level):
  `school-districts/ccd/finance/{year}/?fips={FIPS}`;
  `school-districts/ccd/enrollment/{year}/grade-99/?fips={FIPS}`;
  `school-districts/saipe/{year}/?fips={FIPS}`;
  `school-districts/edfacts/grad-rates/{year}/?fips={FIPS}`.
- Window: school years **2015–2019**. States: California (06), Texas
  (48), New York (36), Florida (12), Massachusetts (25), Wyoming (56).
- Access date: **2026-12-04**. Fetch: 120 sequential requests, ≥ 1 s
  apart, `next` pagination followed; column-filtered at parse time.
- Licence / attribution: public federal data — "Source: National Center
  for Education Statistics (Common Core of Data; EDFacts) and U.S.
  Census Bureau (SAIPE), via the Urban Institute Education Data Portal
  (educationdata.urban.org). Accessed 2026-12-04."
- Rejected sources (documented, do not re-open): College Scorecard API
  needs a data.gov key (HTTP 403 `API_KEY_MISSING`); the Census API
  no-key path now returns a Missing Key page; UCI student datasets have
  no funding, geography, or graduation denominators.

## Fetch outcome

- **Live data — `synthetic: false`** in `data_source.json`. The
  synthetic fallback was not used.
- Panel: **10,659 district-years** (2,364 districts) across **28
  state-years** — not 30: the portal returns **0 EDFacts grad-rate
  rows for TX 2019 and WY 2016** (verified by direct probe:
  `{"count":0,"next":null,"previous":null,"results":[]}`), so no
  complete district-years exist for those two state-years. The 2019
  test year therefore excludes Texas (1,369 district-years, not ~2,330).
- WY 2015 complete-district count (rule D2 thin-margin check): **47**
  — above the threshold of 30, so no quintile-chart exclusion applies.
- The egress path is variably very slow (1–60 s per request); the
  pipeline opens a fresh session per page and retries timeouts up to 5
  times. One request (TX grad-rates 2015 page 2) stalled repeatedly on a
  shared session and completed on fresh sessions.

## Row counts and coverage

Per-state kept district-years (from `data_source.json`):

| State | 2015 | 2016 | 2017 | 2018 | 2019 | Total |
|-------|------|------|------|------|------|-------|
| CA | 420 | 402 | 402 | 402 | 402 | 2,028 |
| TX | 950 | 961 | 958 | 961 | 0 | 3,830 |
| NY | 632 | 632 | 631 | 630 | 629 | 3,154 |
| FL | 67 | 67 | 67 | 67 | 67 | 335 |
| MA | 225 | 225 | 225 | 225 | 224 | 1,124 |
| WY | 47 | 0 | 47 | 47 | 47 | 188 |
| **Total** | **2,341** | **2,287** | **2,330** | **2,332** | **1,369** | **10,659** |

Cleaning counts (whole panel; the counts reconcile exactly:
22,225 finance rows − 3,328 sentinel − 868 enrolment < 100 − 6,431
no grad-rate match − 939 no SAIPE match = 10,659 kept):

- Finance rows fetched: 22,225; grad-rate rows fetched: 134,233.
- Sentinel/missing dollars or enrolment: 3,328 finance rows dropped.
- Enrolment < 100 (rule D1): 868 rows dropped.
- No graduation-rate match: 6,431 rows (includes TX-2019's 1,173 and
  WY-2016's 47 finance rows, plus elementary-only districts with no
  graduation rate).
- No SAIPE match: 939 rows.
- Suppressed all-student grad rows (null `grad_rate_midpt`): **0** —
  suppression in this pull shows up as absent rows, not null rates.
- Enrolment-denominator fallbacks used: 28 (finance enrolment missing,
  `enrollment_fall_responsible` or grade-99 enrolment substituted).
- One district-year with $0 current expenditure/revenue was dropped
  (it would divide by zero in the share metrics).

Coverage of the equity gaps: econ gap on 7,082 district-years
(66.4%); race gap on 4,171 (39.1%).

Unit note: the SAIPE field `est_population_5_17_poverty_pct` is
returned by the API as a **proportion (0–1)**, despite the `_pct`
name (observed range 0.01–0.61, e.g. WY 2016: 0.112583). The pipeline
multiplies values ≤ 1 by 100 to store percent. Poverty bands
(Low <10%, Medium 10–20%, High >20%) are computed from the rounded
stored percent, so they are reproducible from the committed CSVs.

Minimum-n rules (plan §0): D1 enrolment ≥ 100 (enforced); D2 every
panel state-year has n ≥ 30 (smallest: WY state-years, n = 47); D3 gap
cohorts ≥ 30 on both slices; D4 — two per-state bands fall below 30
pooled over 5 years and are pooled with the adjacent band wherever a
per-state band rate is reported: **WY High (n = 13)** and **FL Low
(n = 5)**; D5 every test-year fairness band has n ≥ 30 (Low 554,
Medium 575, High 240 in 2019).

Data extremes (real published values, not errors, left as-is): funding
per pupil $990–$201,845 (median $13,386); graduation rate 0–99%
(median 92.0%); econ gap −35 to +74 pp (mean +4.3 pp); race gap 0–62 pp
(mean +8.5 pp). Total cohort: 5,477,418 students.

## Commit rule for data files

- Small processed data IS committed: every file under 1 MB each
  (panels, the 6 small CSVs, `district_panel.sqlite` at 712,704 bytes),
  day total under 5 MB. `.gitignore` must NOT exclude `data/` — only
  `data/raw/panel_synthetic.csv` (the synthetic fallback, not used) is
  git-ignored.
- No raw full responses are committed (one unfiltered state-year is
  ~10 MB). The committed provenance is the per-state panel CSVs +
  `data_source.json` + this file.
- Re-fetch: `python -m src.data_pipeline --live` (re-fetches all 120
  requests); `--use-cache` resumes from completed per-state panels;
  `--offline` rebuilds everything downstream of the panel with no
  network and never rewrites `data_source.json`.

## Manual validation (one metric, by hand)

Cohort-weighted graduation rate for **CA-2015**, recomputed by hand
from `data/processed/panel_ca.csv` (plain `csv` module, no pipeline
code): Σ(rate × cohort) / Σ(cohort) over the 420 rows, total cohort
418,448 → **88.2912%**, matching `summaries.csv` (88.2912%) to
0.00001 pp (rounding only). Recorded in `test_report.md` by the tester.

## Versions used for this build

Python 3.12.3; pandas 3.1.1, numpy 2.5.5, matplotlib 3.11.2,
scikit-learn 1.9.1, scipy 1.18.1, statsmodels 0.15.0, streamlit 1.67.0,
requests 2.34.2, pytest 9.2.0, pytest-cov 7.1.0, jupyter 1.1.1,
nbformat 5.11.1 (see `requirements.txt`).
