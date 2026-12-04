# Day 27 — Education Inequality Dashboard

> **60-Day Data Analytics + AI Portfolio, Day 27.** A regional
> education-equity dashboard: do school districts that spend more per
> pupil graduate more of their students — and how large are the funding
> and graduation gaps between rich and poor places?

## Problem

How much does funding per pupil vary across districts within a state,
and how much does the graduation rate vary with it, once enrolment and
poverty are accounted for? How large are the graduation gaps between
the best- and worst-funded districts, and between low- and high-poverty
places? How large are the within-district equity gaps, and can a
district's graduation outcome be classified from funding, poverty,
enrolment and revenue mix — evenly across poverty bands? Every rate
carries its denominator; every association is "associated with", never
"causes".

## Dataset

- Source: National Center for Education Statistics (Common Core of
  Data; EDFacts) and U.S. Census Bureau (SAIPE), via the Urban
  Institute Education Data Portal (educationdata.urban.org). No key
  required. Accessed **2026-12-04**.
- Scope: district-year panel, **6 states** (CA, TX, NY, FL, MA, WY) ×
  school years **2015–2019** — **10,659 district-years** (2,364
  districts) across **28 state-years**. Two state-years are absent from
  the source itself: the portal returns 0 EDFacts grad-rate rows for
  TX 2019 and WY 2016, so 2019 excludes Texas.
- Endpoints: CCD finance, CCD enrolment (grade-99), SAIPE child
  poverty, EDFacts grad-rates. Full provenance, fetch counts and
  cleaning counts: [data/README.md](data/README.md); fetch record:
  [data/data_source.json](data/data_source.json).
- Attribution: "Source: National Center for Education Statistics
  (Common Core of Data; EDFacts) and U.S. Census Bureau (SAIPE), via
  the Urban Institute Education Data Portal (educationdata.urban.org).
  Accessed 2026-12-04."

## Tools

Python 3.12.3; pandas 3.1.1, numpy 2.5.5, matplotlib 3.11.2,
scikit-learn 1.9.1, scipy 1.18.1, statsmodels 0.15.0 (OLS),
streamlit 1.67.0, requests 2.34.2, pytest 9.2.0, pytest-cov 7.1.0,
jupyter 1.1.1, nbformat 5.11.1. Pinned versions:
[requirements.txt](requirements.txt).

## Method

- Funding per pupil = current expenditure / fall enrolment; revenue
  shares, instruction share, and SAIPE child-poverty rate alongside.
  NCES sentinels (−1/−2/−9) treated as missing; suppressed graduation
  rates dropped, never imputed; districts with enrolment < 100 excluded.
- District means are **cohort-weighted** (never unweighted means of
  rates), with Wilson 95% CIs. Funding quintiles computed **within
  state-year**; poverty bands Low <10% / Medium 10–20% / High >20%.
- Inference: Pearson r (pooled and within-state-year demeaned);
  cohort-weighted OLS with HC1 robust SEs and state + year fixed
  effects; Welch t-tests for the Q5–Q1 and High–Low gaps and for the
  mean econ/race gaps vs 0.
- Classification: logistic regression and a depth-3 decision tree,
  variants full vs funding-only, train 2015–2018 → test 2019, label =
  graduation rate at/above the district's own state-year median.
  Fairness across poverty bands on the test year only.
- SQL: the panel lives in `data/processed/district_panel.sqlite`
  (one table, 19 columns, dollars as INTEGER, rates as INTEGER
  hundredths of a percent); the 5 canonical queries are verified
  against the CSV summaries within tolerance.
- Full method, definitions and minimum-n rules: [plan.md](plan.md);
  analysis: [notebooks/analysis.ipynb](notebooks/analysis.ipynb).

## Key insights

- **More funding is associated with *lower* graduation rates here, not
  higher.** Pooled Pearson r = −0.17; within-state-year demeaned
  r = −0.11 (n = 10,659). The OLS funding coefficient is −0.14 pp per
  $1,000 (95% CI −0.24 to −0.05, p = 0.003) with poverty, enrolment,
  state and year held fixed (R² = 0.41). Best-funded quintile (Q5)
  cohort-weighted graduation rate 86.4% vs 91.0% for Q1 — a −4.6 pp
  gap. This is observational, not causal: high-spending states such as
  New York ($23,426 mean) graduate fewer students than low-spending
  Texas ($10,535 mean, 91.0%).
- **Poverty is the dominant gradient.** Low-poverty districts graduate
  93.5% (cohort-weighted) vs 84.3% for high-poverty districts; the
  High–Low district-mean gap is −6.3 pp (95% CI −6.7 to −5.9). The OLS
  poverty coefficient is −0.43 pp per 1 pp of child poverty (p < 0.001).
- **Within-district gaps are wide.** Mean econ-disadvantaged gap
  (all students minus econ-disadvantaged) +4.3 pp (n = 7,082); mean
  race gap (max–min across published race slices) +8.5 pp (n = 4,171).
- **The classifier learns poverty, not funding.** Full variant AUC:
  logistic regression 0.71, decision tree 0.73 (test year 2019,
  n = 1,369); funding-only AUC 0.53 / 0.55. The full variant adds
  ~0.18 AUC over funding alone.
- **Fairness gaps are large for the full models.** Logistic regression
  (full) predicts high graduation for 98.4% of Low-poverty test
  district-years but only 1.7% of High-poverty ones
  (demographic-parity difference 0.97; equal-opportunity difference
  0.96). These are descriptive disparities in the data and the model,
  not proof of bias.
- **Recommendation:** a state-level analyst should look first at the
  high-poverty, low-funding districts — where the gaps are widest —
  while remembering the data cannot prove that spending more causes
  higher graduation rates. Details:
  [outputs/insights_summary.md](outputs/insights_summary.md).

## Visuals

![Funding per pupil vs graduation rate](outputs/charts/01_funding_vs_graduation.png)

*Scatter of funding per pupil vs graduation rate (n = 10,659
district-years), coloured by poverty band. Within-state-year demeaned
Pearson r = −0.11 (pooled r = −0.17). x-axis truncated at $60,000
(4 district-years above it, max $201,845).*

![Graduation rate by funding quintile](outputs/charts/02_quintile_gap.png)

*Cohort-weighted graduation rate by within-state-year funding
quintile: Q1 91.0% → Q5 86.4% (Q5–Q1 gap −4.6 pp).*

![Funding and graduation trends by poverty band](outputs/charts/03_poverty_trends.png)

*Graduation-rate and median-funding trends 2015–2019 by poverty band.
Note: 2019 excludes Texas (no grad-rate data for TX 2019).*

![Classifier confusion matrices and ROC curves](outputs/charts/04_classifier.png)

*Confusion matrices (full variant) and ROC curves for both models ×
both variants, test year 2019 (n = 1,369).*

Dashboard preview:

![Education Inequality Dashboard](screenshots/dashboard.png)

## How to run

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m src.data_pipeline --live      # fetch + rebuild (or --offline to replay from the panel)
python -m src.make_charts               # redraw the 4 charts
pytest tests/ -q --cov=src --cov-fail-under=30
streamlit run src/app.py                # dashboard (reads processed CSVs only)
```

## Limitations

- 6 states only (CA, TX, NY, FL, MA, WY), 2015–2019 only; TX 2019 and
  WY 2016 are absent from the source (0 grad-rate rows), so 2019
  excludes Texas and is not directly comparable with earlier years.
- Observational data: no causal identification — funding and poverty
  move together (r = −0.27), and the OLS holds observables fixed only.
- Suppressed small cohorts are dropped; elementary-only districts have
  no graduation rate and are absent from the panel.
- Quintiles are relative within state-year; the classifier predicts a
  median-split label, not a real-world outcome; fairness gaps are
  descriptive.
- The SAIPE poverty field is returned by the API as a proportion (0–1)
  despite its `_pct` name; the pipeline converts it to percent (see
  [data/README.md](data/README.md)).

## License

MIT — see [LICENSE](LICENSE). Copyright (c) 2026 Victor.
