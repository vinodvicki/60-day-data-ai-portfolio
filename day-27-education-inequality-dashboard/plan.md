# Day 27 — Education Inequality Dashboard: Build Plan

**Status:** FROZEN — planner, 2026-12-04.
**Source:** roadmap entry (Education & Students, Phase 2, Days 16–30) +
`research_brief.md`. No extra web searches. Describe only what the
roadmap lists: compare funding, graduation, and outcome trends across
locations with appropriate denominators; deliverable is a regional
education equity dashboard. Core skills per the roadmap: SQL,
statistical inference, classification, dashboards. Suggested data:
UCI student datasets; College Scorecard; Census (brief §1: College
Scorecard and Census considered-and-rejected on documented grounds —
key required — do not re-open; UCI is student-level with no funding
or geography — not the primary source). No models, features, or
analyses beyond the roadmap entry and the brief's definitions (§2).

## 0. Mandatory thin-cell sanity check (read first)

**Rules fixed by this plan (brief §2 sets the district and cohort
rules without a state-year rule; the plan adds the state-year and
band rules below and checks every one against the researcher's
verified per-state counts). No rate is ever reported without its n.
No threshold is ever applied to the OLS or classifier inputs — a
thin group is never dropped from a model, only from a reported rate
(Day 23 lesson: a minimum-support rule must not collapse a model).**

Researcher's verified counts (brief §1, probes 2026-12-04):
- CA, districts CCD finance 2020: **2,153 districts**.
- WY, districts CCD enrolment grade-99, 2022: **58 districts**;
  WY, districts SAIPE 2022: **48 districts**; WY, districts EDFacts
  grad-rates 2019: **393 rows** (≈ 48 districts × subgroup slices).
- CA, schools CCD directory 2022: 10,416 schools — **not used**
  (the directory pull is dropped, §12 item 2).

| Rule | Applies to | Checked against | Result |
|---|---|---|---|
| D1 enrolment ≥ 100 (brief §2); sentinel −1/−2/−9 → missing; null `grad_rate_midpt` → dropped | district inclusion in the panel | CA 2,153 finance LEAs; WY 58 enrolled / 48 SAIPE districts | PASS — CA survives by an order of magnitude even if half its LEAs are tiny/charters; WY's 48 districts are mostly K-12 unified, so only a small minority drops out. Dropped counts are recorded per state-year in `data/README.md`. |
| D2 state-year ≥ 30 complete district-years | within-state-year funding quintiles (≥ 6 districts per quintile) | CA 2,153 (passes by ~70×); WY 48–58 raw (passes at raw level) | PASS, with one thin margin — WY's **post-filter** count is unverified and expected ≈ 35–45. The coder's FIRST build step is to fetch WY 2015 and record the complete-district count. If any state-year falls below 30, that state-year is excluded from the quintile charts **only**, with its n stated — it stays in the pooled OLS, the classifier, and the panel. No collapse is possible. |
| D3 cohort ≥ 30 on **both** slices + both rates non-null (brief §2) | econ-disadvantaged and race equity gaps, per district-year | Grad-rate rows exist only where a cohort exists; small cohorts are suppressed to null and dropped | PASS — D3 is a per-row rule, never a filter on panel entry, so it cannot thin the panel. Gap coverage (share of panel district-years with a gap) is recorded per state. |
| D4 poverty-band rates pooled across the 5 years within a state; a band with n < 30 district-years is pooled with the adjacent band, n stated | band rates in `summaries.csv` and the trend chart | Expected panel ≈ 11,000 district-years (derivation: CA alone ≈ 2,000 — 2,153 finance LEAs in 2020, only unified/high-school districts carry grad rates, ≈ 400/yr × 5 yrs; six-state total ≈ 11,000) | PASS at panel level (every band in the hundreds) and at per-state level except possibly WY High (>20%): WY is low-poverty, so its High band may fall below 30 pooled over 5 years — it is then pooled with Medium for WY, with the n stated. |
| D5 test-year poverty band n ≥ 30 district-years, else omitted with n stated | classifier fairness table (test year 2019) | Test year ≈ 2,200 district-years across 6 states; even a 5% band share is ≈ 110 | PASS — no band is expected to fall below 30 in the pooled test year. Fairness is reported pooled across states for the test year, never per state-year. |

**Check result: every rule is SAFE against the verified counts.**
The only thin margin is WY's post-filter state-year count (rule
D2), and its failure mode is a chart-only exclusion with the n
stated, never a panel or model change. The coder must NOT invent
any other threshold, and must NOT apply D2–D5 to hide a level
that passes it.

## 1. Problem

Do school districts that spend more per pupil graduate more of
their students — and how large are the funding and graduation gaps
between rich and poor places, once enrolment and poverty are
accounted for? The questions this day answers:

1. How much does funding per pupil vary across districts within a
   state, and how much does the graduation rate vary with it
   (funding–graduation association, with poverty and enrolment
   held in the model)?
2. How large is the graduation gap between the best- and
   worst-funded districts (top vs bottom funding quintile, within
   state-year), and between low- and high-poverty places?
3. How large are the within-district equity gaps — the graduation
   gap between all students and economically disadvantaged
   students, and the spread across race groups — and where are
   they widest?
4. Can a district's graduation outcome (above or below its own
   state's yearly median) be classified from funding, poverty,
   enrolment and revenue mix — and does the classifier perform
   evenly across poverty bands?
5. How have funding and graduation moved over 2015–2019, and did
   the gaps narrow or widen?

Every rate carries its denominator; every association is
"associated with", never "causes"; the funding–graduation result
is observational, not causal.

## 2. Audience / decision-maker

An education analyst, school-board member, or policy researcher
comparing districts within states — where the money goes, who
graduates, and whether the gaps are closing. This is an analytics
prototype on public NCES/Census data for 6 states, 2015–2019 — a
regional case study, not a national claim and not an evaluation of
any individual district, school, or student. Every chart is
labelled with its n and its scope; district names are shown only
as identifiers from the public record.

## 3. Data

- Source: Urban Institute Education Data Portal API, base
  `https://educationdata.urban.org/api/v1/`, **no key required**
  (brief §1 — all 8 probes HTTP 200, 2026-12-04). Docs:
  `https://educationdata.urban.org/documentation/`.
- **Scope — FROZEN: district level, 6 states × school years
  2015–2019** (the overlap of finance ≤2020 and grad-rates
  ≤2019). States (with FIPS codes): **California (06), Texas
  (48), New York (36), Florida (12), Massachusetts (25), Wyoming
  (56)**. Choice justification: size mix (CA verified 2,153
  finance LEAs; TX and NY large; MA mid-size; FL few but very
  large county-wide districts; WY small, verified 48 SAIPE
  districts); regions (West, South, Northeast, Mountain West);
  poverty mix (TX and FL higher child poverty; MA and WY lower);
  governance contrast (FL county-wide districts vs MA town-based
  districts). Expected panel ≈ 11,000 district-years (coder
  records actuals).
- **Endpoints (brief §1, verified — reuse, do not re-probe):**
  `school-districts/ccd/finance/{year}/?fips={FIPS}`;
  `school-districts/ccd/enrollment/{year}/grade-99/?fips={FIPS}`;
  `school-districts/saipe/{year}/?fips={FIPS}`;
  `school-districts/edfacts/grad-rates/{year}/?fips={FIPS}`.
  The school-directory endpoint is **not** fetched (the
  free-lunch roll-up is dropped, §12 item 2).
- **Fetch plan:** 6 states × 5 years × 4 endpoints = 120
  requests, sequential only, ≥ 1 s between requests, honour any
  `Retry-After`, stop after 3 consecutive 5xx responses.
  Pagination: default page is 10,000 rows and `?limit=` is
  ignored — follow the `next` URL if present (no multi-page pull
  is expected: the largest pull, CA finance, is 2,153 rows).
  **Column-filter at parse time** — keep only the fields listed
  in §3.1; never hold a full ~10 MB response, and never write a
  raw full response to disk. Pipeline supports `--live |
  --offline | --use-cache`: `--live` fetches and rebuilds
  everything; `--use-cache` resumes from committed (or partial)
  panel CSVs without re-fetching completed states (the pipeline
  writes each state's panel file as that state's 5 years
  complete, so a killed run resumes, Day 20 lesson);
  `--offline` rebuilds everything downstream of the panel from
  the committed panel CSVs with no network and must not rewrite
  `data_source.json` when a live record exists.
- **Raw data is NOT committed.** One unfiltered state-year is
  ~10 MB, so the brief's rule governs: store the processed
  district-year panel, never raw full responses. `data/raw/`
  holds no committed files on the live path; the committed
  provenance is the per-state panel CSVs + `data_source.json`
  (fetch record) + `data/README.md` (counts). The synthetic
  fallback writes `data/raw/panel_synthetic.csv` only
  (git-ignored, seed 42, clearly labelled).
- **Synthetic fallback (brief §4, seed 42) ONLY to the
  clearly-marked synthetic file, never overwriting real data:**
  trigger is the Urban portal returning non-200 / timeout on
  every attempt after the retry rule. File
  `data/raw/panel_synthetic.csv`, same panel schema as §4,
  6 states × 40 districts × 5 years = 1,200 district-years;
  `data_source.json` records `synthetic: true` + `seed: 42`;
  README + dashboard carry a visible "synthetic fallback data"
  label. The probe returned 200, so this is a contingency only.
  Synthetic parameters (brief §4, plus plan-added fields in
  §12 item 13): funding per pupil lognormal, median ≈ $13,500,
  σ(log) ≈ 0.28, clipped to [$6,000, $30,000]; poverty
  Beta(α=2.2, β=8) × 100, clipped to [2, 45]; enrolment
  lognormal, median ≈ 2,500, clipped to [100, 60,000];
  grad_rate = 84 + 0.35 × (funding − 13,500)/1,000 − 0.45 ×
  poverty + N(0, 3), clipped to [60, 99]; cohort =
  round(enrolment × 0.07), minimum 30; revenue shares local ~
  N(45, 12)%, state ~ N(45, 12)%, federal = 100 − local − state,
  each clipped to [0, 90]; instruction share ~ N(60, 5)%,
  clipped to [40, 80]; econ gap ~ N(−8, 3) percentage points,
  clipped to [−25, 0]; race gap ~ N(6, 3), clipped to [0, 20].
- **Attribution everywhere:** "Source: National Center for
  Education Statistics (Common Core of Data; EDFacts) and U.S.
  Census Bureau (SAIPE), via the Urban Institute Education Data
  Portal (educationdata.urban.org). Accessed 2026-12-04."
- **Known gaps from the researcher (carried, not repaired here):**
  College Scorecard / Census rejected on documented grounds
  (brief §1) — do not re-open; per-state counts for TX, NY, FL,
  MA were not probed — the coder verifies them at fetch time
  and records them (rule D2 check, §0); classifier and OLS
  metrics not yet measured — the coder trains and reports them.

### 3.1 Definitions (copied from brief §2 — the coder implements these exactly)

Unit of analysis: **district-year** (≈ 11,000 rows: 6 states ×
5 years, after the §0 filters). All rates are percentages
(0–100) in the CSVs; all dollar amounts are whole dollars.

**Kept columns at fetch/parse (the only fields the pipeline
reads):**
- Finance: `leaid, fips, year, rev_total, rev_fed_total,
  rev_state_total, rev_local_total, exp_current_elsec_total,
  exp_current_instruction_total, enrollment_fall_school,
  enrollment_fall_responsible`.
- Enrolment (grade-99, race 99, sex 99): `leaid, year,
  enrollment`.
- SAIPE: `leaid, district_name, year,
  est_population_5_17_poverty_pct`.
- Grad-rates: `leaid, lea_name, year, cohort_num,
  grad_rate_midpt, race, econ_disadvantaged, disability, lep,
  homeless, foster_care`.

**Derived metrics (denominators explicit everywhere):**
- **Funding per pupil** = `exp_current_elsec_total /
  enrollment_fall_school`, USD. Fallback denominator:
  `enrollment_fall_responsible` only if `enrollment_fall_school`
  is missing/sentinel; if both are missing, the district-year
  is dropped. If the finance enrolment is missing/sentinel but
  the grade-99 enrolment pull has a value, that value is the
  fallback (the enrolment endpoint's role is fixed here, §12
  item 5) and the substitution is counted in `data/README.md`.
- **Revenue per pupil** = `rev_total /
  enrollment_fall_school` (same denominator rule).
- **Instruction share** = `exp_current_instruction_total /
  exp_current_elsec_total` (percent).
- **Revenue shares** = `rev_local_total / rev_total`,
  `rev_state_total / rev_total`, `rev_fed_total / rev_total`
  (percent; local share is the property-tax-dependence proxy).
- **Graduation rate** = `grad_rate_midpt` from EDFacts,
  **all-student slice only** (`race=99,
  econ_disadvantaged=99, disability=99, lep=99, homeless=99,
  foster_care=99`), 4-year adjusted cohort graduation rate,
  percent. Cohort size = `cohort_num`. **District means are
  always weighted by `cohort_num`, never unweighted means of
  rates.** A cohort-weighted rate over a set S is
  Σ(rateᵢ × cohortᵢ) / Σ(cohortᵢ), with a Wilson 95% CI computed
  on k = round(rate × Σcohort / 100), n = Σcohort.
- **Econ-disadvantaged equity gap** = `grad_rate_midpt(all) −
  grad_rate_midpt(econ_disadvantaged=1)` within district-year,
  only where both slices are non-null and **both** slices'
  `cohort_num ≥ 30` (rule D3). Positive = all-student rate
  higher. A negative gap is possible and is reported as-is.
- **Race equity gap** = max − min `grad_rate_midpt` across the
  published race slices (`race ≠ 99`) within district-year,
  only where ≥ 2 slices are non-null with `cohort_num ≥ 30`
  (rule D3). This max–min form is fixed here because the brief
  does not give race code values (§12 item 3); the slices
  contributing are counted (`race_slices_n`), never named by
  an unverified code mapping.
- **Child poverty rate** = `est_population_5_17_poverty_pct`
  (SAIPE, ages 5–17, percent).
- **Poverty band:** Low < 10%, Medium 10–20%, High > 20%.
- **Funding quintile:** Q1 (lowest) … Q5 (highest) computed
  **within state-year** on funding per pupil, over complete
  district-years only (rule D2). A district's class is relative
  to its own state's distribution in its own year, never pooled
  across states.
- **Suppression handling:** `grad_rate_low` / `grad_rate_high`
  are ignored (null when the rate is published exactly);
  `grad_rate_midpt` is the rate. Rows with null
  `grad_rate_midpt` are dropped from the panel and counted per
  state-year in `data/README.md`.
- **Sentinel handling:** any negative value (−1/−2/−9) in a
  dollar or enrolment field is missing, never a real amount; a
  district-year missing any field a metric needs is dropped
  from that metric (and from the panel if a core field —
  funding, enrolment, grad rate, poverty — is missing).
  Counts are recorded per state-year.
- **Merge keys:** `leaid` normalised to a zero-padded 7-char
  string + `year`, across all four endpoints. Merge coverage
  (finance rows with no grad-rate / SAIPE / enrolment match) is
  recorded per state-year.
- **District name:** from SAIPE `district_name`, fallback to
  grad-rates `lea_name`, else empty string — never invented.

**Statistical inference (roadmap core skill).**
- **Pearson r** funding per pupil vs graduation rate: (a)
  pooled over the panel; (b) within-state-year demeaned
  (both variables demeaned by their state-year mean, then
  correlated) — the demeaned r is the headline, because raw
  dollars are not comparable across states.
- **OLS:** `grad_rate_pct ~ funding_per_pupil_1000 +
  poverty_rate_pct + log(enrollment) + C(state) + C(year)`,
  **cohort-weighted** (weights = `cohort_num`), HC1 robust
  standard errors, fitted with statsmodels. Report the funding
  coefficient per $1,000 with 95% CI, p-value, R², adjusted R²,
  n. State plainly that this is observational, not causal.
  Funding and poverty are correlated — the correlation is
  reported in `inference.csv`'s note, and no causal reading is
  offered anywhere.
- **Gap tests (two-sample t-tests on district-level rates, with
  95% CI of the difference, n stated):** Q5 vs Q1 graduation
  gap (panel-pooled, within-state-year quintiles); High vs Low
  poverty-band graduation gap; plus one-sample t-tests of the
  mean econ gap and mean race gap against 0. All tests are
  reported with statistic, p-value, effect size, CI and n in
  `inference.csv`.
- **No causal claims anywhere.**

**Classification (roadmap core skill — exactly two models).**
- **Task:** predict `high_grad` = 1 if a district-year's
  graduation rate is ≥ the **median graduation rate of its own
  state-year** (median over complete district-years in that
  state-year), else 0. The label uses only the outcome
  distribution of that state-year; the median is never a
  feature. Base rate ≈ 50% by construction.
- **Models:** logistic regression (`max_iter=1000`) and
  decision tree (`max_depth=3`, for interpretability). **No
  model beyond these two.**
- **Variants:** (a) **full** — funding per pupil, poverty rate,
  log(enrolment), local/state/federal revenue shares;
  (b) **funding_only** — funding per pupil alone. The gap
  between them is itself a finding: how much poverty,
  enrolment and revenue mix add beyond funding alone.
- **Split: by year — train 2015–2018, test 2019** (brief: "split
  by year"). No stratification across years; the test year is
  held out whole. `random_state=42` everywhere.
- **Metrics:** accuracy, precision/recall/F1 **for the high
  class**, ROC-AUC, confusion counts (tn/fp/fn/tp). Never
  accuracy alone.
- **Preprocessing (fixed):** `StandardScaler` on all numeric
  features for logistic regression (the tree uses the same
  pipeline — scaling is harmless there). One `Pipeline` per
  model, so train and predict can never drift apart. No
  categorical features exist in this task.
- **Shipped read:** after evaluation, nothing is serialised —
  the models are re-trained in-memory from the panel CSVs at
  `random_state=42`, so the metrics are always reproducible
  from the committed data. No model file is committed.

**SQL (roadmap core skill — this day DOES use SQL).**
- The panel is loaded into a SQLite database,
  `data/processed/district_panel.sqlite`, table
  `district_panel` (≈ 11,000 rows, 19 columns — §4). **Money is
  stored as INTEGER dollars and every rate/share as INTEGER
  hundredths of a percent** (`*_bp` columns, e.g. a graduation
  rate of 87.5% is stored as 8750) so the DB stays under 1 MB
  (§12 item 9); the canonical SQL queries divide by 100.0 to
  recover percent. The notebook runs five canonical SQL queries
  live against this database and the pipeline verifies the SQL
  results match the CSV summaries within tolerance
  (0.01 percentage points for rates, exact for counts):
  1. `SELECT state, COUNT(*) FROM district_panel GROUP BY state`
     — panel size by state.
  2. `SELECT state, AVG(funding_per_pupil) FROM district_panel
     GROUP BY state` — mean funding per pupil by state.
  3. `SELECT poverty_band, SUM(grad_rate_bp * cohort_num) /
     SUM(cohort_num) / 100.0 FROM district_panel GROUP BY
     poverty_band` — cohort-weighted graduation rate by poverty
     band.
  4. `SELECT funding_quintile, SUM(grad_rate_bp * cohort_num) /
     SUM(cohort_num) / 100.0 FROM district_panel GROUP BY
     funding_quintile` — cohort-weighted graduation rate by
     funding quintile.
  5. `SELECT state, AVG(econ_gap_bp) / 100.0 FROM
     district_panel WHERE econ_gap_bp IS NOT NULL GROUP BY
     state` — mean econ-disadvantaged gap by state.
- The DB is committed (must stay under 1 MB). The app reads the
  CSVs; the notebook reads the DB for the SQL section and the
  CSVs elsewhere. No other storage format is used.

### 3.2 Fairness testing design (roadmap: classification + equity)

Fairness testing is core to this day — it shapes the file tree
(`src/fairness.py`, `fairness.csv`), the dashboard (a dedicated
fairness panel), and the notebook.

**Groups tested (1 grouping, 3 levels):** child-poverty band
(Low <10% / Medium 10–20% / High >20%). Poverty is the equity
dimension the roadmap's "compare across locations" points at;
state is the slicer, not a fairness group (funding systems are
state-run; raw dollars are never pooled across states).

**Metrics (per model × variant × poverty band, test year 2019
only, each with its band n):**
- per-band observed high-graduation rate (share of the band's
  district-years at/above their state-year median);
- per-band predicted-positive rate — share of the band
  predicted high-graduation;
- per-band recall for the high class;
- **demographic-parity difference** — max − min
  predicted-positive rate across the three bands;
- **equal-opportunity difference** — max − min high-class
  recall across the three bands.

**Scope (fixed by this plan):** test year 2019 only (the
held-out year). The classifier is never scored on its training
years. Bands with test-year n < 30 district-years are omitted
with their n stated (rule D5; §0 check passes — no band is
expected to fall below 30).

**Framing (fixed):** fairness results are descriptive
disparities in the data and in the model — they show where the
classifier performs differently across poverty bands, not why.
No causal claim about any band. A gap is never presented as
proof of bias in a district or a state, and never as a reason
to penalise, rank, or fund a district differently. The
limitations section (§7) carries the interpretation limits.

## 4. File tree (exact)

```
day-27-education-inequality-dashboard/
├── README.md  requirements.txt  .gitignore  LICENSE  pyproject.toml
├── .pre-commit-config.yaml
├── research_brief.md  plan.md
├── checkpoint-stage1-researcher.md  checkpoint-stage2-planner.md
├── checkpoint-stage3-coder.md  checkpoint-stage4-tester.md
├── checkpoint-stage5-optimizer.md  checkpoint-stage6-publisher.md
├── coder_handoff.md  test_report.md  optimizer_handoff.md
├── publisher_handoff.md
├── data/
│   ├── README.md
│   ├── data_source.json
│   ├── raw/
│   │   └── (only if the Urban portal is unreachable:
│   │        panel_synthetic.csv, git-ignored, seed 42,
│   │        clearly labelled; NO raw full responses ever)
│   └── processed/
│       ├── panel_ca.csv
│       ├── panel_tx.csv
│       ├── panel_ny.csv
│       ├── panel_fl.csv
│       ├── panel_ma.csv
│       ├── panel_wy.csv
│       ├── equity_gaps.csv
│       ├── summaries.csv
│       ├── inference.csv
│       ├── ols_results.csv
│       ├── classifier_metrics.csv
│       ├── fairness.csv
│       └── district_panel.sqlite
├── notebooks/analysis.ipynb
├── src/
│   ├── __init__.py
│   ├── data_pipeline.py
│   ├── stats.py
│   ├── classify.py
│   ├── fairness.py
│   ├── sql_queries.py
│   ├── make_charts.py
│   └── app.py
├── outputs/
│   ├── insights_summary.md
│   └── charts/
│       ├── 01_funding_vs_graduation.png
│       ├── 02_quintile_gap.png
│       ├── 03_poverty_trends.png
│       └── 04_classifier.png
├── screenshots/dashboard.png
└── tests/
    ├── conftest.py
    ├── test_pipeline.py
    ├── test_stats.py
    ├── test_classify.py
    ├── test_fairness.py
    ├── test_sql.py
    ├── test_make_charts.py
    └── test_smoke.py
```

**FROZEN processed-file list:** the 6 per-state panel CSVs + 6
small CSVs above + `district_panel.sqlite` + `data/data_source.json`
are the complete processed set. No file is added after the first
pipeline run — if a chart or the app needs a number, it reads one
of these files. The pipeline writes the panel CSVs + the DB +
`data_source.json` on `--live`; `stats.py` / `classify.py` /
`fairness.py` write the remaining CSVs from the panel (they need
no network, so `--offline` rebuilds them from the committed panel).

- `data/processed/panel_{ca,tx,ny,fl,ma,wy}.csv` — one row per
  district-year in that state, ≈ 11,000 rows total (CA ≈ 2,000;
  TX ≈ 4,500; NY ≈ 3,000; FL ≈ 350; MA ≈ 1,000; WY ≈ 200 —
  coder records actuals). Columns (20, exact order): `state,
  leaid, district_name, year, enrollment, funding_per_pupil,
  revenue_per_pupil, instruction_share_pct, local_share_pct,
  state_share_pct, federal_share_pct, grad_rate_pct,
  cohort_num, poverty_rate_pct, econ_gap_pct,
  econ_cohort_num, race_gap_pct, race_slices_n,
  funding_quintile, poverty_band`. Dollars are INTEGER whole
  dollars; rates/shares are percent (0–100) with 2 decimals;
  `funding_quintile` is Q1–Q5; `poverty_band` is
  Low/Medium/High; gap columns are null where rule D3 is not
  met; `district_name` may be empty string, never invented.
  Each file must stay under 1 MB (the pipeline asserts this).
- `data/processed/equity_gaps.csv` — projection of the panel:
  one row per district-year where `econ_gap_pct` or
  `race_gap_pct` is non-null. Columns: `state, leaid, year,
  econ_gap_pct, econ_cohort_num, race_gap_pct,
  race_slices_n`.
- `data/processed/summaries.csv` — one row per group level.
  Columns: `scope, grouping, level, n_districts, n_cohort,
  grad_rate_w_pct, ci_low_pct, ci_high_pct,
  funding_per_pupil_median, funding_per_pupil_mean`. Scopes:
  `state` (6 rows, pooled over years), `state_year` (30 rows,
  level like `CA-2015`), `year` (5 rows), `poverty_band`
  (3 rows, panel-pooled), `funding_quintile` (5 rows,
  panel-pooled). `grad_rate_w_pct` is the cohort-weighted rate
  (§3.1) with a Wilson 95% CI on total cohort; band/quintile
  rows pool across states only for the *rate* — quintile labels
  stay within-state-year by construction. A band level with
  n < 30 district-years is pooled with the adjacent band per
  rule D4, with the pooling recorded in `data/README.md`.
- `data/processed/inference.csv` — one row per test. Columns:
  `test, statistic, p_value, effect_size, effect_label,
  ci_low, ci_high, n, note`. Tests (7 rows): Pearson r pooled;
  Pearson r within-state-year demeaned; OLS funding
  coefficient (effect_size = coefficient per $1,000, CI from
  the robust SEs; note carries R² and the funding–poverty
  correlation); Q5–Q1 graduation gap t-test; High–Low poverty
  band graduation gap t-test; mean econ gap vs 0 t-test; mean
  race gap vs 0 t-test.
- `data/processed/ols_results.csv` — one row per coefficient.
  Columns: `term, coef, std_err, t_value, p_value, ci_low,
  ci_high`. Terms: const, `funding_per_pupil_1000`,
  `poverty_rate_pct`, `log_enrollment`, 5 state dummies, 4 year
  dummies (16 rows). Model fit (R², adjusted R², n, F) is
  carried in the OLS row of `inference.csv` and in the notebook.
- `data/processed/classifier_metrics.csv` — one row per
  (model, variant). Columns: `model, variant, n_train, n_test,
  accuracy, precision_high, recall_high, f1_high, roc_auc, tn,
  fp, fn, tp`. Models: logistic_regression, decision_tree
  (max_depth=3). Variants: full, funding_only. Train 2015–2018,
  test 2019.
- `data/processed/fairness.csv` — one row per (model, variant,
  poverty_band). Columns: `model, variant, scope, poverty_band,
  n, observed_high_rate, predicted_positive_rate, recall_high,
  demographic_parity_diff, equal_opportunity_diff`. Scope is
  `test_2019` only. The two gap metrics are repeated per row of
  a (model, variant) group, so the gaps are readable from the
  CSV alone. Bands omitted under rule D5 are recorded in
  `data/README.md`, never silently dropped.
- `data/processed/district_panel.sqlite` — one table,
  `district_panel`, ≈ 11,000 rows, 19 columns (no
  `district_name`): `state TEXT, leaid TEXT, year INTEGER,
  enrollment INTEGER, funding_per_pupil INTEGER,
  revenue_per_pupil INTEGER, instruction_share_bp INTEGER,
  local_share_bp INTEGER, state_share_bp INTEGER,
  federal_share_bp INTEGER, grad_rate_bp INTEGER, cohort_num
  INTEGER, poverty_rate_bp INTEGER, econ_gap_bp INTEGER,
  econ_cohort_num INTEGER, race_gap_bp INTEGER,
  race_slices_n INTEGER, funding_quintile TEXT, poverty_band
  TEXT`. `_bp` = hundredths of a percent (rate × 100, rounded);
  dollars are INTEGER whole dollars; gap/cohort columns are
  nullable. Must stay under 1 MB (the pipeline asserts this).
- `data/data_source.json` — source, portal base URL, the 4
  endpoints, states with FIPS codes, years 2015–2019, access
  date 2026-12-04, per-state-year fetched/kept counts, total
  district-years, `synthetic: false` (or `synthetic: true` +
  `seed: 42` when the synthetic fallback is used).

**No serialized model file** is committed: both classifiers are
re-trained in-memory from the panel CSVs at `random_state=42`,
so the metrics are always reproducible from the committed data.

## 5. Per-file responsibilities

- `src/data_pipeline.py` — live fetch (120 sequential requests,
  ≥ 1 s apart, `Retry-After` honoured, stop after 3 consecutive
  5xx; follow `next` pagination; column-filter at parse per
  §3.1; never write a raw full response); merge on
  (zero-padded 7-char `leaid`, `year`); sentinel/suppression
  handling (§3.1); enrolment fallback denominator with
  substitution counted; build the 6 panel CSVs (one per state,
  written as each state's 5 years complete, for `--use-cache`
  resume), the SQLite DB (integer-scaled per §4) + run the 5
  canonical SQL queries and verify them against the CSV
  summaries within tolerance; write `equity_gaps.csv`,
  `summaries.csv`, `inference.csv`, `ols_results.csv` +
  `data_source.json`; synthetic fallback writes
  `data/raw/panel_synthetic.csv` only, never overwriting real
  data. CLI: `--live | --offline | --use-cache`. No network in
  `--offline`. Offline run must not rewrite `data_source.json`
  when a live record exists and must reproduce the downstream
  processed files from the committed panel (byte-identical for
  deterministic CSVs; tolerance-based for model-derived CSVs
  and content-based for the SQLite DB — §11 CI lessons).
  `def fetch_state_year(state_fips: str, year: int) -> dict`
  `def build_panel(state: str) -> pd.DataFrame`
  `def build_sqlite(panels: list[pd.DataFrame], db_path: Path) -> None`
  `def main() -> None` (argparse for the three modes).
- `src/stats.py` — pure functions; no I/O except through explicit
  arguments:
  `def wilson_ci(k: int, n: int) -> tuple[float, float]`
  (95% Wilson interval);
  `def cohort_weighted_rate(df: pd.DataFrame) -> tuple[float, float, float]`
  (rate, CI low, CI high from rate/cohort columns);
  `def pearson_r(x: pd.Series, y: pd.Series) -> tuple[float, float]`
  (r, p-value);
  `def demeaned_r(df: pd.DataFrame, x: str, y: str, group: str) -> tuple[float, float]`
  (within-state-year demeaned Pearson r);
  `def ols_fit(df: pd.DataFrame) -> object`
  (statsmodels cohort-weighted OLS with HC1 robust SEs, §3.1);
  `def ttest_two_sample(a: pd.Series, b: pd.Series) -> dict`
  (t, p, mean difference, 95% CI of the difference);
  `def ttest_one_sample(x: pd.Series) -> dict`
  (t, p, mean, 95% CI);
  `def funding_quintile(s: pd.Series) -> pd.Series`
  (Q1–Q5 within one state-year; raises on n < 30 — rule D2 is
  enforced by the caller, never silently pooled here);
  `def poverty_band(rate: float) -> str`
  (Low < 10, Medium 10–20, High > 20);
  `def clean_finance_value(v: float) -> float | None`
  (negative sentinel → None).
  Every function returns a value on valid input and raises only
  on a genuinely empty frame; a single bad row never aborts a
  summary (it is counted and reported).
- `src/classify.py` — pure functions; no I/O except through
  explicit arguments:
  `def make_label(df: pd.DataFrame) -> pd.Series`
  (`high_grad` = grad rate ≥ own state-year median);
  `def make_features(df: pd.DataFrame, variant: str) -> tuple[pd.DataFrame, pd.Series]`
  (variant `full` or `funding_only`; the §3.1 feature lists);
  `def split_by_year(X, y, years) -> tuple[...]`
  (train 2015–2018, test 2019);
  `def train_evaluate(X_train, y_train, X_test, y_test, model: str) -> dict`
  (logistic_regression `max_iter=1000` / decision_tree
  max_depth=3; accuracy, precision/recall/F1 for the high
  class, ROC-AUC, confusion counts tn/fp/fn/tp);
  `def fit_all(df: pd.DataFrame) -> dict`
  (trains both models × both variants, returns the metrics
  table; also writes `classifier_metrics.csv` via the pipeline
  driver, not inside this module).
  No model file is written; training is in-memory only.
- `src/fairness.py` — pure functions; no I/O except through
  explicit arguments:
  `def fairness_table(df_test, y_true, y_pred, model: str, variant: str) -> pd.DataFrame`
  (per poverty band: n, observed high rate,
  predicted-positive rate, high-class recall; bands with n < 30
  omitted with the omission recorded, never silently dropped);
  `def gap_metrics(table: pd.DataFrame) -> dict`
  (demographic-parity difference, equal-opportunity difference
  for one model × variant).
  Scope is the 2019 test year only (§3.2).
- `src/sql_queries.py` — the 5 canonical SQL queries from §3.1
  as string constants (`SQL_PANEL_BY_STATE`,
  `SQL_FUNDING_BY_STATE`, `SQL_GRAD_BY_POVERTY_BAND`,
  `SQL_GRAD_BY_QUINTILE`, `SQL_ECON_GAP_BY_STATE`) +
  `def run_queries(db_path: Path) -> dict[str, pd.DataFrame]`.
  No other SQL is written anywhere — the notebook and the tests
  import these constants.
- `src/make_charts.py` — draws the 4 charts from processed CSVs
  only, to scale, legible, 1280 px wide. Every rate is shown
  with its n. `def main() -> None`.
- `src/app.py` — Streamlit education-equity dashboard: reads
  processed CSVs only — never the live API, never a raw file.
  Layout (§5.1): KPI row, funding-vs-graduation panel, equity
  gaps panel, trends panel, classifier + fairness panel,
  methodology and limitations panel (always visible), footer
  attribution; visible "synthetic fallback data" label if
  `data_source.json` says so.
- `notebooks/analysis.ipynb` — reads processed CSVs + the SQLite
  DB (SQL section only); reproduces the headline numbers and the
  4 charts inline; runs the §3.1 consistency checks (panel row
  counts sum to the `data_source.json` total; SQL results match
  the CSV summaries within tolerance; quintile labels recomputed
  per state-year; classifier metrics within the ranges the coder
  records at build time); `_find_root()` from the notebook file
  location (Day 1 lesson); also executable from a copy without
  `data/raw/` (it never touches raw).
- `tests/conftest.py` — sys.path bootstrap (Day 17 fix: adds the
  day folder to `sys.path` so `src.*` imports resolve) + a small
  seeded synthetic fixture (test-only, clearly labelled; never
  written to `data/`).
- `tests/test_pipeline.py` — panel shape (6 state files, 20
  columns, year range 2015–2019, state set exactly the 6
  frozen states); derived columns (quintile labels recomputed
  within state-year; poverty bands from the SAIPE rate);
  sentinel handling (no negative dollar/enrolment value in any
  panel file); enrolment ≥ 100 on every panel row; rule D2
  (every state-year in the panel has n ≥ 30, with the count
  recorded); offline rebuild (byte-identical for deterministic
  CSVs; tolerance-based for model-derived CSVs; content-based
  for the SQLite DB — §11 CI lessons); `data_source.json` not
  clobbered by an offline run; per-state-year counts match
  `data_source.json`.
- `tests/test_stats.py` — Wilson CI construction (width shrinks
  with n; contains the observed rate); cohort-weighted rate vs
  hand-computed values; demeaned r on a toy frame; quintile
  boundaries (Q1 lowest … Q5 highest, within one state-year);
  poverty-band boundaries (9.99 Low, 10.00 Medium, 20.00
  Medium, 20.01 High); sentinel cleaning (−1/−2/−9 → None);
  t-test helpers vs hand-computed values.
- `tests/test_classify.py` — split is by year (train
  2015–2018, test 2019 only); label is the state-year median
  (about half the rows high in every state-year); both models
  train on both variants; metrics in [0, 1]; high-class recall
  reported (not accuracy alone); full variant beats
  funding-only on AUC for both models (sanity: poverty and
  enrolment add signal beyond funding alone — re-check once if
  it fails, it is a sanity check, not a law); no leakage (the
  state-year median is never a feature; `grad_rate_pct` itself
  is never a feature); deterministic re-train (same metrics on
  repeat, within tolerance).
- `tests/test_fairness.py` — every fairness rate carries its n;
  no band with n < 30 appears in `fairness.csv`; gaps are max −
  min across bands; recall is computed on the high class only;
  parity/opportunity differences are in [0, 1].
- `tests/test_sql.py` — DB exists, table `district_panel` has
  the frozen 19 columns and the panel row count; each canonical
  query returns the expected shape; SQL panel counts match the
  panel CSVs exactly; SQL cohort-weighted rates match
  `summaries.csv` within 0.01 percentage points; SQL mean
  funding matches `summaries.csv` within $1.
- `tests/test_make_charts.py` — charts render from the processed
  CSVs (files exist, non-empty, PNG headers valid).
- `tests/test_smoke.py` — README embeds the 4 charts + dashboard
  preview + the attribution line, all referenced files exist,
  no secrets in tree.
- `requirements.txt` — pinned at optimizer time to the
  venv-verified versions (pandas, numpy, matplotlib,
  scikit-learn, scipy, **statsmodels**, streamlit, requests,
  pytest, pytest-cov, jupyter, nbformat). **statsmodels is new
  this day** — it is the OLS library for the roadmap's
  statistical-inference core skill (§12 item 12). plotly is NOT
  used (remove it from the scaffold's Day 1 list).
  `src/requirements.txt` already forwards to it for Streamlit
  Cloud; do not list versions twice.

### 5.1 Streamlit dashboard layout (education-equity dashboard)

- **Header:** title, scope statement ("6 states, 2015–2019,
  district-year panel — a regional case study, not a national
  claim and not an evaluation of any individual district"),
  access date, and the §3 attribution line.
- **Controls (sidebar):** state multi-select (default all 6);
  poverty-band filter (all / Low / Medium / High); year slider
  (2015–2019); classifier variant toggle (full / funding_only).
- **KPI row:** district-years (n), districts (n), median
  funding per pupil, median graduation rate, mean econ gap.
- **Funding panel:** chart 01 (scatter + OLS line) with the
  demeaned Pearson r and the OLS funding coefficient (per
  $1,000, with CI) beside it; the observational-not-causal note
  directly underneath.
- **Equity gaps panel:** chart 02 (quintile gap) + the econ-gap
  and race-gap distributions by state (mean gap, n of
  district-years with a gap, share of panel covered); the
  cohort ≥ 30 rule stated on the panel.
- **Trends panel:** chart 03 (funding and graduation trends by
  poverty band, 2015–2019) with n per band-year.
- **Classifier panel:** chart 04 (confusion matrices + ROC) +
  the metrics table (both models × both variants) + the fairness
  table (per-band rates, recall, both gap metrics, test year
  2019); the descriptive-not-causal framing printed on the
  panel itself.
- **Methodology and limitations panel:** denominators, sentinel
  and suppression handling, quintile/band definitions, the
  observational caveat, the WY thin-margin note (§0), always
  visible (not behind a collapsed section).
- **Footer:** the §3 attribution line; visible "synthetic
  fallback data" label if `data_source.json` says so.

### 5.2 Notebook structure (`notebooks/analysis.ipynb`)

1. Setup + `_find_root()` (Day 1 lesson) + load the 6 panel
   CSVs (never raw, never the live API).
2. Data: the 6 states, the 4 endpoints, the fetch record, the
   cleaning counts (sentinels, suppression, merge coverage),
   the College Scorecard / Census rejection.
3. Descriptive: funding and graduation distributions by state,
   state-year table, poverty-band table.
4. Inference: Pearson r (pooled + demeaned), OLS with fixed
   effects (coefficient, CI, p, R²), gap tests (Q5–Q1,
   High–Low, econ gap vs 0, race gap vs 0).
5. SQL: the 5 canonical queries run live against
   `district_panel.sqlite`, verified against the CSV summaries
   within tolerance.
6. Classification: both models × both variants, confusion
   matrices, per-class metrics, the year-split framing.
7. Fairness: the §3.2 panel — per-band rates, recall, both gap
   metrics, test year 2019, with n on every rate.
8. Findings + limitations + consistency checks.

## 6. Charts (4, all embedded in the day README Visuals section at build time)

1. `01_funding_vs_graduation.png` — scatter of funding per
   pupil vs graduation rate, one point per district-year,
   coloured by poverty band, with the pooled OLS fit line; the
   demeaned Pearson r and n annotated; axes labelled with
   units (USD per pupil; percent).
2. `02_quintile_gap.png` — cohort-weighted mean graduation rate
   by within-state-year funding quintile (Q1–Q5, panel-pooled),
   with n (district-years) and total cohort per quintile, and
   the Q5–Q1 gap with its 95% CI annotated.
3. `03_poverty_trends.png` — two panels: (a) cohort-weighted
   graduation rate 2015–2019 by poverty band; (b) median funding
   per pupil 2015–2019 by poverty band — each line labelled with
   its band n.
4. `04_classifier.png` — two panels: (a) confusion matrices for
   logistic regression and decision tree (full variant, test
   year 2019), high class highlighted; (b) ROC curves for both
   models × both variants (4 curves), AUCs annotated.

## 7. Insights brief (outputs/insights_summary.md)

One short brief: the 6-state / 2015–2019 / ≈11,000
district-year counts; funding and graduation distributions;
Pearson r (pooled + demeaned); the OLS funding coefficient with
CI, p-value and R²; the Q5–Q1 and High–Low gaps with CIs; the
mean econ and race gaps; the classifier metrics (both models ×
both variants, test year 2019); the fairness gaps across poverty
bands; plus **3 findings** (e.g. the funding–graduation
association after poverty and fixed effects; the size of the
quintile gap; what the full variant adds over funding alone)
and **1 actionable recommendation** (e.g. what a state-level
analyst should look at first — the high-poverty, low-funding
districts — given what the data cannot prove). Every number
traceable to the panel CSVs / `summaries.csv` /
`inference.csv` / `ols_results.csv` / `classifier_metrics.csv` /
`fairness.csv` / `equity_gaps.csv`. One line notes the WY
thin-margin (§0) and one line notes the observational caveat.
Limitations disclosed in full: 6 states only, 2015–2019 only,
observational (no causal identification), suppressed small
cohorts dropped, elementary-only districts have no graduation
rate and are absent from the panel, quintiles are relative
within state-year, the classifier predicts a median-split label
not a real-world outcome, and fairness gaps are descriptive.

## 8. Success criteria checklist (from the roadmap — all must pass)

- [ ] Problem statement + audience written (README)
- [ ] Data provenance documented (data/README.md, incl. the 4
      endpoints, the 6 states + FIPS codes, the 2015–2019 window,
      the access date, the per-state-year fetched/kept counts,
      the sentinel/suppression/merge counts, and the College
      Scorecard / Census rejection)
- [ ] 2+ labelled charts produced (4 produced)
- [ ] 3 findings + 1 actionable recommendation
      (outputs/insights_summary.md)
- [ ] README with setup instructions, sample outputs, limitations
- [ ] No credentials in the repo; no huge files committed (every
      file under 1 MB, day total under 5 MB, per plan §3/§4;
      SQLite under 1 MB; no raw full responses committed)
- [ ] One metric manually validated and recorded (tester
      hand-checks one figure — e.g. the cohort-weighted
      graduation rate for one state-year — from the committed
      CSVs, recomputed by hand and recorded in `test_report.md`)
- [ ] Pipeline runs end-to-end from a clean checkout (`--live`
      fetches and rebuilds; `--offline` replays from the
      committed panel, byte-identical for deterministic files)
- [ ] Notebook runs top-to-bottom without errors (reads processed
      CSVs + SQLite only; also executable from a copy without
      `data/raw/`)
- [ ] SQL queries run against the committed SQLite DB and match
      the CSV summaries within tolerance (5 canonical queries,
      §3.1); inference reported with CIs and effect sizes, never
      a rate without its n; classification limited to the two
      specified models with per-class high-class metrics and
      both variants; fairness tested across the §3.2 poverty
      bands with both gap metrics and the n < 30 rules enforced
      (§0)
- [ ] Minimum-n rules enforced exactly as specified (§0: D1–D5);
      no state-year reported with n < 30 in a quintile chart;
      no poverty band reported with n < 30 without pooling;
      no fairness band reported with test-year n < 30
- [ ] Limitations disclosed on every surface (README, insights
      summary, notebook, dashboard — §7)

## 9. Risks & mitigations

- One unfiltered state-year is ~10 MB and `?limit=` is ignored
  → the pipeline column-filters at parse time and never writes
  a raw full response; the panel is the committed provenance
  (§3).
- NCES sentinels (−1/−2/−9) would corrupt dollar means → they
  are treated as missing (§3.1); a test pins that no negative
  dollar/enrolment value survives into any panel file.
- Grad-rate suppression (null `grad_rate_midpt`) would bias
  small-district rates → suppressed rows are dropped and
  counted per state-year, never imputed.
- Grad-rates rows repeat per subgroup slice → the headline rate
  is filtered to the all-student slice only; slices are used
  only for the gap metrics.
- Raw dollars are not comparable across states → quintiles are
  within state-year, the headline r is demeaned, and the OLS
  carries state fixed effects; no pooled-dollar comparison is
  ever shown without that note.
- WY is the thin margin for rule D2 (§0) → the coder checks WY
  2015 first; the failure mode is a chart-only exclusion with
  the n stated, never a panel or model change.
- The race-gap definition tempts an unverified code mapping →
  the max–min form (§3.1) needs no race codes at all.
- A fairness gap tempts a causal or punitive reading → the
  descriptive-not-causal framing is printed on the fairness
  panel itself and carried in the limitations (§3.2, §7).
- The classifier predicts a median-split label, not a real
  outcome → the label definition and the year-split framing sit
  beside every classifier number.
- Live fetch may be killed mid-run (Day 20 lesson) → the
  pipeline writes each state's panel file as that state
  completes and `--use-cache` resumes without re-fetching.
- CI flakes from byte-exact comparisons (Day 26, stages 7–8)
  → the §11 rules below: sqlite by content, model-derived CSVs
  tolerance-based, version-stamp test with a different version.
- The validator's data-size check reads `data/` on disk → the
  panel CSVs + SQLite are committed and each is asserted under
  1 MB by the pipeline; note any false FAIL, do not weaken the
  scanner.
- Day 26 is fully live (head 8e74ec70) — do NOT touch it. The
  Day 25 coverage mismatch (81.02% vs 81.11%) stays open — do
  NOT bundle a fix into Day 27.

## 10. Build order

researcher (done) → planner (this file) → coder (venv, pipeline,
stats, classification, fairness, SQL, charts, app, notebook,
tests, gates) → tester (independent re-verification + smoke +
hand-validation) → optimizer (gaps only, re-run gates) →
publisher (stage PNGs first, then text push — STAGING ONLY in this
run, no GitHub writes).

## 11. Quality gates the coder must pass (before handoff)

- `black --check` + `ruff check` clean (from inside the day folder).
- `mypy src tests` clean — run from inside the day folder,
  strict-by-default (`disallow_untyped_defs = true` in
  `pyproject.toml`); do NOT run mypy from inside `src/` and do NOT set
  `mypy_path = "src"` (AGENTS.md mypy rule).
- `pytest --cov=src` passes with coverage at/above the threshold of
  **30** (CHANGELOG.md "Coverage" section: lowest published day, Day 08,
  measures 34.94%, rounded down to the nearest 5 → 30; a floor, not a
  target). Invoke as `--cov=src --cov-fail-under=30`. Run from the day
  folder **AND** from the repo root (Day 17 lesson: the orchestrator's
  `validate` re-runs pytest from the repo root).
- Notebook runs top-to-bottom with `nbconvert` exit 0, 0 error cells —
  and also from a copy without `data/raw/` (it never touches raw).
- Streamlit smoke: fresh port **8502+** (never 8501), HTTP 200 on `/`
  and on `/_stcore/health`, real full-page screenshot to
  `screenshots/dashboard.png` (Day 10 tall-viewport method —
  `~/workspace/day24_shot.py` pattern, adapted for this day's
  wait text; keep any run script under `~/workspace/`, not /tmp),
  server killed + port verified free.
- Orchestrator `validate` **11/11** from inside the day folder.
- `tests/conftest.py` adds the day folder to `sys.path` (Day 17 fix).
- Chart images must be EMBEDDED in the README Visuals section at build
  time (not linked to an external host).
- `.gitignore` must NOT exclude `data/` — only
  `data/raw/panel_synthetic.csv` is git-ignored (adapt the scaffold
  `.gitignore`, which names `*_synthetic.json`); diff it against this
  plan before sign-off (Day 1 lesson).
- **Day 26 CI-flake lessons, applied as test rules (not optional):**
  1. **SQLite compared by CONTENT, never md5 bytes** — same
     tables, same schema (column names, declared types, not-null
     and primary-key flags, in order), same row count, same
     per-column value multiset; exact for INTEGER/TEXT columns.
     SQLite stamps the writing library's version at header
     offset 96–99 on every write, and the runner's system
     libsqlite3 cannot be pinned — byte identity across machines
     is not a property the pipeline can promise (Day 26 stage 8:
     committed file stamped 3045001, CI rebuild 3046001, same
     content, different md5).
  2. **Model-derived CSVs tolerance-based, never byte-exact** —
     `classifier_metrics.csv` and `fairness.csv` (and any file
     carrying model output) are compared within tolerance in the
     offline-rebuild test: last-bit solver differences across
     BLAS/CPU can flip a published rounding digit (Day 26 stage
     7: one probability sat 4.4e-10 from a rounding boundary).
     Deterministic CSVs (panel, summaries, inference,
     ols_results, equity_gaps) stay byte-exact. Use the Day 26
     micro-unit rule (integer micro-units, diff ≤ 1) for
     probabilities, not a naive float `abs diff ≤ 1e-6` (two
     6-decimal strings one quantum apart can differ by slightly
     more than 1e-6 as float64s).
  3. **Version-stamp regression test** — the test that proves
     rule 1 must stamp a SQLite version **DIFFERENT from the
     committed file's own** into header bytes 96–99 (e.g. if the
     committed file stamps 3045001, the test stamps 3046001)
     and assert the content comparison still passes; stamping
     the file's own version would pass vacuously and prove
     nothing. Include a genuine-change rejection test alongside
     it (changed value, dropped row — each must raise).
  4. **Stable sorts with explicit tie-breakers** — any CSV
     whose row order depends on a float sort (model outputs,
     rates) is sorted with `kind="stable"` plus an explicit
     tie-breaker column (e.g. `state, leaid, year`), so row
     order is deterministic across sort implementations (Day 26
     stage 7: quicksort vs mergesort gave different orders on
     tied probabilities).

## 12. Brief-vs-plan differences (plan wins)

1. **Geography fixed.** The brief (§1) recommends "6 states ×
   2015–2019" without naming them. The plan fixes California
   (06), Texas (48), New York (36), Florida (12), Massachusetts
   (25), Wyoming (56) with the justification in §3, and freezes
   the panel years 2015–2019.
2. **Free/reduced-lunch roll-up dropped.** The brief (§2) lists
   it as an optional need indicator needing the school-directory
   pull. The plan drops it — SAIPE is the poverty measure, and
   the directory pull (10–12 MB per state-year) buys nothing
   the panel needs.
3. **Race gap operationalised as max–min.** The brief (§2) says
   "the same for race slices" without giving race code values.
   The plan fixes the race gap as max − min across published
   race slices with cohort ≥ 30 (§3.1) — a code-free definition
   that needs no unverified mapping.
4. **Minimum-n rules fixed and checked.** The brief (§2) sets
   enrolment < 100 and cohort ≥ 30 without a state-year rule.
   The plan adds rules D2 (state-year ≥ 30), D4 (band pooling)
   and D5 (test-year band n ≥ 30) and checks all five rules
   against the researcher's verified counts in §0; the only thin
   margin is WY's post-filter count, with a chart-only failure
   mode.
5. **Enrolment endpoint role fixed.** The brief (§1) lists the
   enrolment endpoint without fixing its role. The plan fixes it
   as the fallback denominator source (used only when finance
   enrolment is missing/sentinel) plus a consistency check —
   the headline denominator stays the finance record's own
   enrolment.
6. **Classification variants fixed.** The brief (§2) defines the
   task without fixing variants or the split. The plan fixes
   variants full vs funding_only and the split as train
   2015–2018 → test 2019 (§3.1).
7. **OLS spec fixed.** The brief (§2) gives the formula without
   weighting, standard errors, or fixed-effect detail. The plan
   fixes cohort weights, HC1 robust SEs, and state + year fixed
   effects, with statsmodels as the library (§3.1).
8. **Processed files frozen; raw not committed.** The brief
   describes the outputs without fixing their on-disk form and
   says never to commit raw full responses. The plan fixes the
   frozen set (§4): 6 per-state panel CSVs + 6 small CSVs +
   SQLite + `data_source.json`; `data/raw/` holds no committed
   files on the live path, and `--offline` replays from the
   committed panel.
9. **SQLite integer-scaled storage.** The brief does not specify
   storage form. The plan fixes it (§3.1, §4): dollars as
   INTEGER, rates/shares as INTEGER hundredths of a percent
   (`*_bp`), so the ≈ 11,000-row panel stays under 1 MB; the
   canonical SQL queries divide by 100.0.
10. **UCI supplement NOT included.** The brief (§1) leaves it to
    the planner ("at most a small illustration"). The plan
    excludes it — the dashboard must not depend on it, and a
    second dataset would add a second fetch and scope beyond the
    roadmap's regional comparison.
11. **College Scorecard / IPEDS higher-education layer NOT
    included.** The brief (§1) notes the Urban portal's
    `college-university` endpoints as an option. The plan
    excludes them — the K-12 district panel is the core the
    roadmap asks for.
12. **statsmodels ADDED.** The brief does not name an inference
    library. Day 26 explicitly had no statsmodels (no OLS that
    day); this day's roadmap core skill is statistical
    inference with an OLS model, so the plan adds statsmodels
    as the OLS library (§5).
13. **Synthetic fallback fields added.** The brief (§4) defines
    the synthetic panel without instruction share or gap fields.
    The plan adds them (§3) so the synthetic panel has exactly
    the live panel's columns and the notebook/dashboard run
    unchanged.

## 13. Token note

One verification, reused everywhere: the researcher's probe (brief
§1) is the only live data verification this day — the coder
fetches, the tester verifies the coder's run, nobody re-probes.
The planner's per-state counts in §0 are the researcher's probe
numbers, not a second probe. The optimizer and publisher reuse
the tester's verified figures verbatim (row counts, funding and
graduation figures, OLS coefficient, gap sizes, classifier
metrics, fairness gaps); nobody recomputes a finding from scratch
— a spot-check from the committed CSVs is the most that is ever
needed. Each handoff carries its own output + the one upstream
file the next role must read (brief + plan for the coder, report
for the optimizer), not the whole history. Minimal edits: fix
clear gaps only; do not refactor working code; do not add
dependencies; do not re-run a live fetch when the data is already
verified in the tree.
