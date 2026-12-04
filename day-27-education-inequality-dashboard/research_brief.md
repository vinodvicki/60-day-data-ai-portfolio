# Day 27 — Education Inequality Dashboard: Research Brief

**Status:** VERIFIED — one lean probe pass, 2026-12-04 (America/Los_Angeles).
**Business question:** Do school districts that spend more per pupil graduate more of their students — and how large are the funding and graduation gaps between rich and poor places, once enrolment and poverty are accounted for?
**Roadmap entry (verbatim):** Problem/analysis — "Compare funding, graduation, and outcome trends across locations with appropriate denominators." GitHub deliverable — "Regional education equity dashboard." Core skills — SQL, statistical inference, classification, dashboards. Suggested data — UCI student datasets; College Scorecard; Census.

## 1. Verified data sources (probe results, 2026-12-04)

### PRIMARY — Urban Institute Education Data Portal API (no key required) ✅

- Base URL: `https://educationdata.urban.org/api/v1/`
- Docs: `https://educationdata.urban.org/documentation/` (read 2026-12-04)
- Auth: **none — no API key needed.** All probes below returned HTTP 200 with no key.
- Response format: JSON `{"count", "next", "previous", "results": [...]}`. Pagination: default page size **10,000 rows**; follow the `next` URL for further pages. The `?limit=N` query parameter is **ignored** (CA directory with `limit=3` still returned 10,000 of 10,416 rows).
- Rate limit: **no documented limit found** on the docs page. Polite-use rule for the coder: sequential requests only, ≥1 s between requests, honour any `Retry-After`, stop after 3 consecutive 5xx responses.
- Coverage: NCES Common Core of Data (CCD), EDFacts, Census SAIPE. Public federal data; attribute "NCES via the Urban Institute Education Data Portal".

Verified endpoints (all probed 2026-12-04, small pulls only):

| # | Endpoint | Probe | Result |
|---|---|---|---|
| 1 | `GET /api/v1/school-districts/ccd/finance/{year}/?fips={FIPS}` | CA, 2020 | HTTP 200, **count 2,153 districts**, 10,535,701 bytes |
| 2 | `GET /api/v1/school-districts/ccd/finance/{year}/?fips={FIPS}` | CA, 2021 | HTTP 200, **count 0** — no 2021 finance data in the portal yet |
| 3 | `GET /api/v1/school-districts/ccd/enrollment/{year}/grade-99/?fips={FIPS}` | WY, 2022 | HTTP 200, **count 58**, 5,224 bytes |
| 4 | `GET /api/v1/school-districts/saipe/{year}/?fips={FIPS}` | WY, 2022 | HTTP 200, **count 48**, 13,876 bytes |
| 5 | `GET /api/v1/school-districts/edfacts/grad-rates/{year}/?fips={FIPS}` | WY, 2019 | HTTP 200, **count 393 rows**, 108,432 bytes |
| 6 | `GET /api/v1/schools/edfacts/grad-rates/{year}/?fips={FIPS}` | WY, 2019 | HTTP 200, **count 665 rows**, 243,967 bytes |
| 7 | `GET /api/v1/schools/ccd/directory/{year}/?fips={FIPS}` | CA, 2022 | HTTP 200, **count 10,416 schools**, 11,753,971 bytes (10,000 on page 1, 416 on page 2) |
| 8 | `GET /api/v1/schools/ccd/directory/{year}/?fips={FIPS}` | WY, 2023 | HTTP 200, **count 367 schools**, 434,738 bytes |

Available year ranges (from the `educationdata` R-package endpoint table, cross-checked against probes):
- Districts CCD finance: 1991, 1994–**2020** (2020 is the latest year with data; 2021 returns 0 rows).
- Districts CCD enrolment: 1986–2023; `grade-99` = total enrolment, `race=99`/`sex=99` = all students.
- Districts EDFacts grad-rates: **2010–2019** (2019 is the latest).
- Districts SAIPE: 1995, 1997, 1999–2023.
- Schools CCD directory: 1986–2023.

**Recommended aligned panel: district level, school years 2015–2019** (the overlap of finance ≤2020 and grad-rates ≤2019). SAIPE and enrolment cover those years too.

Key fields (verified in probe payloads):
- Finance: `leaid`, `fips`, `year`, `rev_total`, `rev_fed_total`, `rev_state_total`, `rev_local_total`, `rev_local_prop_tax`, `exp_total`, `exp_current_elsec_total`, `exp_current_instruction_total`, `exp_current_supp_serve_total`, `enrollment_fall_school`, `enrollment_fall_responsible`.
- Enrolment: `leaid`, `year`, `grade` (99 = total), `race`, `sex`, `enrollment`.
- SAIPE: `leaid`, `district_name`, `year`, `est_population_5_17`, `est_population_5_17_poverty`, `est_population_5_17_poverty_pct`.
- Grad-rates: `leaid`, `lea_name`, `year`, `cohort_num`, `grad_rate_midpt`, `grad_rate_low`, `grad_rate_high`, `race`, `econ_disadvantaged`, `disability`, `lep`, `homeless`, `foster_care` (code 99 = all students in each disaggregation).
- Directory (school level, for free-lunch share / locale if needed): `ncessch`, `leaid`, `enrollment`, `free_or_reduced_price_lunch`, `teachers_fte`, `urban_centric_locale`, `county_code`, `charter`.

Data-quality traps the coder must handle (observed in probes):
- **NCES sentinel values in finance fields:** `-1` = missing, `-2` = not applicable, `-9` = suppressed (e.g. `rev_local_parent_govt: -2` in the first CA 2020 record). Treat any negative value in a dollar/enrolment field as missing, never as a real amount.
- **Grad-rate suppression:** `grad_rate_high` / `grad_rate_low` are `null` when the rate is published exactly; `grad_rate_midpt` is the rate to use. Small cohorts are published as ranges or suppressed — drop rows with null `grad_rate_midpt` and record how many were dropped.
- **Grad-rates rows are one per subgroup:** the WY 2019 district pull has 393 rows for 48 districts because each district repeats across race / econ-disadvantaged / disability / LEP / homeless / foster-care slices. Filter to `race=99, econ_disadvantaged=99, disability=99, lep=99, homeless=99, foster_care=99` for the headline all-student rate; use the slices only for gap analysis.
- **Size warning:** one state-year of finance is ~10 MB and one state-year of directory ~12 MB (CA). The coder MUST select only the listed columns at fetch/parse time and store a processed district-year panel — never commit raw full responses. Committed data must stay under the portfolio rule (≤1 MB per file, ≤5 MB per day folder). Recommend a compact geography (planner to fix: e.g. 6 states × 5 years) rather than all 50 states.

### REJECTED as primary — College Scorecard API (needs a key Victor does not have) ❌

- `GET https://api.data.gov/ed/collegescorecard/v1/schools?per_page=1&fields=school.name,school.state,latest.cost.tuition.in_state` (no key) → **HTTP 403**, body: `{"error": {"code": "API_KEY_MISSING", "message": "College Scorecard requires an API Key for access. To obtain a key, visit https://api.data.gov/signup..."}}`.
- The API needs a data.gov key; Victor has none on record. **Not usable as the primary source.** Do not build the pipeline around it.
- Bulk CSV alternative: the "All Data Files" zip is ~470 MB (`College_Scorecard_Raw_Data_06102026.zip`, release June 10 2026, host `ed-public-download.scorecard.network`); a third-party curation note records it answering HTTP 403 (CloudFront) in Oct 2026, and my probe of the old `ed-public-download.app.cloud.gov` host returned HTTP 404 `unknown_route`. Too large to commit and unreliable to fetch — **not recommended**. Note the same Scorecard/IPEDS content is reachable key-free through the Urban portal's `college-university` endpoints (e.g. `ipeds/grad-rates` 1996–2017, `scorecard/*` 1996–2020) if the planner wants a higher-education outcome layer; the K-12 district panel above is the core.

### REJECTED as primary — Census API (no-key path is now closed) ❌

- `GET https://api.census.gov/data/2023/acs/acs5?get=NAME,B01003_001E&for=state:06` (no key) → **HTTP 302 → `https://api.census.gov/data/missing_key.html`**, response header `X-DataWebAPI-KeyError: 1`, body is an HTML "Missing Key" page inviting a key signup.
- As of this probe (2026-12-04) the Census API **requires a key even for small pulls**; the historical no-key/demo path no longer works. Victor has no Census key on record. **Not usable.** Census poverty context is instead covered by SAIPE through the Urban portal (endpoint 4 above), which needs no key.

### SUPPLEMENTARY ONLY — UCI student datasets (Days 25–26) ⚠️

- Days 25–26 used the UCI student performance and student dropout datasets: student-level rows (a few hundred students each, Portuguese secondary-school / higher-education students), with grades, study habits and dropout flags — **no funding, no geography, no graduation-rate denominators, no district or state field**.
- They **cannot carry the regional funding/graduation comparison alone**. At most they can appear as a small student-level illustration (e.g. "what predicts one student's outcome" vs "what predicts a district's outcome"). The planner decides whether to include them; the dashboard must not depend on them.

## 2. Metrics to compute

All metrics are district-year unless stated. Denominators are explicit everywhere (roadmap: "appropriate denominators").

| Metric | Definition | Denominator / notes |
|---|---|---|
| Funding per pupil (headline) | `exp_current_elsec_total / enrollment_fall_school` — current expenditure per enrolled pupil, USD | Enrolment = fall membership from the same finance record; use `enrollment_fall_responsible` only if `enrollment_fall_school` is missing. Exclude districts with enrolment < 100 (tiny-district noise) and any negative sentinel. |
| Revenue per pupil | `rev_total / enrollment_fall_school` | Secondary funding view. |
| Instruction share | `exp_current_instruction_total / exp_current_elsec_total` | Where the money goes. |
| Local / state / federal revenue shares | `rev_local_total / rev_total`, `rev_state_total / rev_total`, `rev_fed_total / rev_total` | Funding-source mix; local share is the property-tax-dependence proxy (`rev_local_prop_tax` also available). |
| Graduation rate (headline) | `grad_rate_midpt` from EDFacts, all-student slice only | 4-year adjusted cohort graduation rate, %. Cohort size = `cohort_num`; weight district means by cohort size, never take unweighted means of rates. |
| Graduation equity gap | `grad_rate_midpt(all) − grad_rate_midpt(econ_disadvantaged=1)` and the same for `race` slices, within district-year | Only where both slices are non-null and cohort ≥ 30. |
| Child poverty rate | `est_population_5_17_poverty_pct` (SAIPE) | Ages 5–17 poverty, %. |
| Free/reduced-lunch share (school-level roll-up, optional) | `sum(free_or_reduced_price_lunch) / sum(enrollment)` over a district's schools | Alternative need indicator if SAIPE is dropped; needs the directory pull. |
| Funding–graduation association | Pearson r and OLS: `grad_rate ~ funding_per_pupil + poverty_rate + log(enrollment)`, state and year fixed effects | Statistical-inference core skill. Report coefficient, 95% CI, p-value, R²; state plainly that this is observational, not causal. |
| Equity gap (regional) | Difference in mean graduation rate between top- and bottom-quintile funding districts, and between low- and high-poverty district groups | Quintiles computed **within state-year** (never pooled across states with different funding levels). |
| Classification (core skill) | Predict "high-graduation district" (`grad_rate_midpt` ≥ state-year median) from funding per pupil, poverty rate, enrolment, revenue shares — logistic regression + a shallow decision tree, train/test split by year | Report accuracy, precision/recall, ROC-AUC and feature importances; the tree must be depth ≤ 3 so it stays readable in the dashboard. |

### Classification scheme for regions (for the dashboard)

1. **By state** — the primary map/slicer (funding systems are state-run; never pool raw dollars across states).
2. **By child-poverty band (SAIPE):** Low <10%, Medium 10–20%, High >20%.
3. **By funding-per-pupil quintile, within state-year:** Q1 (lowest) … Q5 (highest). Quintile labels are recomputed per state-year so a district's class is relative to its own state's distribution.
4. Dashboard views: state choropleth/table of funding per pupil vs graduation rate; trend lines 2015–2019 by poverty band; quintile gap chart; classification model card.

## 3. Licence / attribution

- Urban Institute Education Data Portal: public federal data (NCES CCD, EDFacts, Census SAIPE) republished by the Urban Institute; free to use, no key. Attribute in README and dashboard footer: "Source: National Center for Education Statistics (Common Core of Data; EDFacts) and U.S. Census Bureau (SAIPE), via the Urban Institute Education Data Portal (educationdata.urban.org). Accessed 2026-12-04."
- College Scorecard / Census API: not used (key required — see §1).
- UCI datasets (if used as a supplement): UCI Machine Learning Repository, CC BY 4.0; cite the repository.

## 4. Synthetic-fallback note (define only — do NOT create synthetic data now)

If the Urban portal is unreachable at build time (5xx / timeout after 3 retries), the coder generates a clearly-marked synthetic district-year panel with **seed 42** and files named `data/raw/*_synthetic.json` (git-ignored), recording `synthetic: true, seed: 42` in `data_source.json`. Parameters (planner/coder to implement, not the researcher):
- Scope: 6 states × 40 districts × 5 years (2015–2019) = **1,200 district-years** (6 × 40 × 5 = 1,200).
- `funding_per_pupil`: lognormal, median ≈ $13,500, σ(log) ≈ 0.28, clipped to [$6,000, $30,000].
- `poverty_rate_pct`: Beta(α=2.2, β=8) × 100, clipped to [2, 45].
- `enrollment`: lognormal, median ≈ 2,500, clipped to [100, 60,000].
- `grad_rate_pct`: 84 + 0.35 × (funding_per_pupil − 13,500)/1,000 − 0.45 × poverty_rate_pct + N(0, 3), clipped to [60, 99].
- `cohort_num`: round(enrollment × 0.07), minimum 30.
- Revenue shares: local ~ N(45, 12)%, state ~ N(45, 12)%, federal = 100 − local − state, each clipped to [0, 90].
- The synthetic panel must reproduce the same column names as the live panel so the notebook and dashboard run unchanged.

## 5. Verification status

- [x] Endpoints confirmed against live probes (date + exact HTTP status recorded above, 2026-12-04)
- [x] Key requirements checked honestly: College Scorecard API needs a key (403 API_KEY_MISSING); Census API now needs a key (302 to missing_key.html, `X-DataWebAPI-KeyError: 1`); Urban portal needs no key (HTTP 200 throughout)
- [x] Endpoint name conflict resolved by test: `graduation-rates` → HTTP 404; correct name is `grad-rates` (confirmed in the `educationdata` R-package endpoint table and by live HTTP 200 probes)
- [x] Year-range conflict resolved by test: finance 2021 returns 0 rows (latest is 2020); grad-rates end at 2019; aligned panel is 2015–2019
- [x] Totals recomputed from the listed counts: CA directory page 1 (10,000) + page 2 (10,416 − 10,000 = 416) = 10,416 schools; synthetic scope 6 × 40 × 5 = 1,200 district-years
- [ ] (Coder's job, not researcher's) Live fetch of the chosen geography — do not re-probe here

## 6. Handoff for the planner

**One line:** Build a district-level 2015–2019 equity panel for a compact set of states from the key-free Urban Institute Education Data Portal (CCD finance + EDFacts grad-rates + SAIPE poverty + CCD enrolment), with funding per pupil, graduation rate and poverty as the three core series, quintile/poverty-band region classes, an OLS funding→graduation model and a small interpretable classifier — and keep every fetch column-filtered and small, because one unfiltered state-year is ~10 MB.
