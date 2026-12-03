# Day 26 — Student Dropout Risk Explorer: Research Brief

**Status:** VERIFIED — researcher probe complete 2026-12-03 (Thursday).
**Sector:** Education, Phase 2 (Days 16–30).
**Roadmap entry (verbatim, build only this):** "DAY 26 | Student Dropout Risk Explorer. Problem / analysis: Model dropout signals using public/anonymized student records and test fairness across groups. GitHub deliverable: Risk indicator model with ethics and limitations sheet." The education-section core skills (listed under Day 27, same section) are: SQL, statistical inference, classification, dashboards. Suggested data (same section): UCI student datasets; College Scorecard; Census.
**Business question:** For students at a higher-education institution, which signals available at enrolment and after the first two semesters are associated with dropping out — and does the risk indicator treat student groups fairly?

## 1. Data source — verified by probe

- **Source:** UCI Machine Learning Repository, dataset 697 "Predict Students' Dropout and Academic Success" (Realinho, Martins, Machado & Baptista, 2021). DOI: 10.24432/C5MC89.
- **Download URL (verified HTTP 200, 2026-12-03):** `https://archive.ics.uci.edu/static/public/697/data.csv` — single file, 495,642 bytes, md5 `9471116fe2990555ad12ecb543b3f792`. **The coder downloads this direct `data.csv`, not the zip** (see the trap in §1.2).
- **Landing page (verified HTTP 200):** `https://archive.ics.uci.edu/dataset/697/predict+students+dropout+and+academic+success` (592,554 bytes fetched).
- **API metadata (verified HTTP 200):** `https://archive.ics.uci.edu/api/dataset?id=697` — returns JSON with `uci_id: 697`, `num_instances: 4424`, `num_features: 36`, `target_col: ["Target"]`, `has_missing_values: "no"`, `year_of_dataset_creation: 2021`, `last_updated: "Mon Feb 26 2024"`. The API `data_url` is the same direct `data.csv` above.
- **Licence / terms:** CC BY 4.0 (stated on the landing page: "licensed under a Creative Commons Attribution 4.0 International license"). No key, no login, no rate limit observed (probe requests all 200, ~1–2 s each).
- **Attribution line (README + `data/README.md` + dashboard footer):** "Data: UCI Machine Learning Repository, Predict Students' Dropout and Academic Success dataset (Realinho, Martins, Machado & Baptista, 2021), DOI 10.24432/C5MC89, downloaded 2026-12-03. Students enrolled in undergraduate degrees at one higher-education institution in Portugal."
- **Probe artefacts:** probe script outputs + log at `~/workspace/day26_probe/` (`day26_probe_log.jsonl`, `api697.json`, `landing.html`, `data.csv` copy, `dataset697.zip` copy). No example solutions were fetched and nothing was copied; endpoints and data only.

### 1.1 Why UCI, not the other two suggested sources

- **College Scorecard** (U.S. Department of Education, `https://api.data.gov/ed/collegescorecard/v1/schools`): probe 2026-12-03 returned **HTTP 403 without a key** — the API requires a free API key — and it returns institution-level aggregates (graduation rates, earnings), not student-level records. No student-level dropout-signal modelling or group-fairness test is possible from it. **Not used** — recorded here so the choice is auditable.
- **U.S. Census** (e.g. American Community Survey via `https://api.census.gov`): probe 2026-12-03 returned **HTTP 302** on the test query, and it is geography-level aggregate data (tract/county), with no student records, enrolment data, or dropout outcomes. **Not used** — same reason.
- **UCI is the only suggested source that contains student-level dropout outcomes plus group attributes.** The plan therefore builds on UCI alone and says so in the README; the other two are listed as considered-and-rejected, not silently dropped.

### 1.2 What the file contains (verified from the downloaded file, not from memory)

| File | Rows | Columns | Separator | Encoding |
|---|---|---|---|---|
| `data.csv` | 4,424 | 37 (36 features + `Target`) | `,` (comma) | UTF-8 **with BOM** — read with `utf-8-sig` |

- **Single file — no merge involved.** There is no second file and no student-ID column, so there is no merge key and no merge-row-count trap. Each row is one student; **4,424 rows = 4,424 students** (Day 25 lesson applied and closed: the row count here IS the student count, because nothing is joined). Verified: 0 exact duplicate rows.
- **No missing values** (verified: 0 empty cells in all 37 columns).
- **Target — `Target`, three classes, status at the end of the normal duration of the course** (dataset's own definition): `Graduate` 2,209 (49.93%), `Dropout` 1,421 (32.12%), `Enrolled` 794 (17.95%). "Enrolled" means still enrolled at the end of the normal course duration — neither graduated nor dropped out; it is a censored outcome, not a success.
- **Feature groups:** enrolment-time (marital status, application mode/order, course, daytime/evening, previous qualification + grade, nationality, parents' qualification/occupation, admission grade, displaced, special needs, debtor, tuition up to date, gender, scholarship, age at enrolment, international) and 1st/2nd-semester performance (credited / enrolled / evaluations / approved / grade / without evaluations per semester) plus three macro variables (unemployment rate, inflation rate, GDP).
- **Grade scale:** semester grades 0–20 (1st-sem grade range 0–18.875, 2nd-sem 0–18.571); admission grade and previous-qualification grade 0–200. Age at enrolment 17–70, median 20.
- **Macro variables are cohort-level, not student-level:** unemployment rate has only 10 distinct values, inflation 9, GDP 10 across all 4,424 rows. They must not be presented as per-student measurements.

**Trap caught by the probe (recorded for the planner/coder):** the static zip (`.../static/public/697/predict+students+dropout+and+academic+success.zip`, HTTP 200, 533,344 bytes, md5 `287bbb2a21cf094a13d7f53c805b61c2`) contains a **different-format** `data.csv`: semicolon-separated, different header casing (`Marital status` vs `Marital Status`), and a trailing tab in one header (`Daytime/evening attendance\t`). Same 4,424 rows and same target counts, but the coder must use the **direct `data.csv`** (comma-separated, clean headers) and must not parse the zip version. The direct file's md5 is `9471116fe2990555ad12ecb543b3f792`; a re-download must match it or the mismatch is reported, not silently accepted.

### 1.3 Totals — recomputed from the downloaded file (Day 25 lesson: never trust a printed total)

| Quantity | Recomputed value | How |
|---|---|---|
| Rows (students) | **4,424** | `len(data.csv)`; matches API `num_instances: 4424` |
| Columns | **37** | header count (36 features + `Target`) |
| Dropout | **1,421 / 4,424 = 32.12%** | counted |
| Enrolled | **794 / 4,424 = 17.95%** | counted |
| Graduate | **2,209 / 4,424 = 49.93%** | counted |
| Binary dropout (Dropout vs Graduate + Enrolled) | **1,421 vs 3,003 (67.88%)** | counted |
| No missing values | **0 empty cells** | counted |
| Exact duplicate rows | **0** | counted |

### 1.4 Fairness groups available in the data (only what the data actually contains)

| Grouping (column, coding) | Levels and n | Dropout rate by level (probe) |
|---|---|---|
| Gender (`Gender`: 0 = female, 1 = male) | F 2,868 · M 1,556 | F 25.1% · M 45.1% |
| Scholarship holder (`Scholarship holder`: 1 = yes) | yes 1,099 · no 3,325 | yes 12.2% · no 38.7% |
| Debtor (`Debtor`: 1 = yes) | yes 503 · no 3,921 | yes 62.0% · no 28.3% |
| Tuition fees up to date (`Tuition fees up to date`: 1 = yes) | yes 3,896 · no 528 | yes 24.7% · no 86.6% |
| Age at enrolment (bands) | 17–19: 1,952 · 20–24: 1,334 · 25–29: 427 · 30+: 711 | 17–19: 21.0% · 20–24: 28.6% · 25–29: 57.6% · 30+: 54.1% |
| Displaced (`Displaced`: 1 = yes) | yes 2,426 · no 1,998 | yes 27.6% · no 37.5% |
| Daytime/evening (`Daytime/evening attendance`: 1 = daytime) | daytime 3,941 · evening 483 | daytime 30.8% · evening 42.9% |
| International (`International`: 1 = yes) | yes 110 · no 4,314 | yes 29.1% · no 32.2% |
| Educational special needs | yes 51 · no 4,373 | yes 33.3% · no 32.1% |
| Marital status | single 3,919 · married 379 · divorced 91 · facto union 25 · widower 4 · legally separated 6 | (see thin-cell rule below) |
| Nationality (`Nacionality`: 1 = Portuguese) | Portuguese 4,314 · other 110 across 20 codes | (see thin-cell rule below) |
| Course | 17 courses, largest 766 (code 9500), smallest 33 | course-level rates reportable with n shown |

**Thin-cell rule (planner must fix in the plan):** do not report a dropout rate for any group with n < 30 — marital-status widower (n=4) and legally separated (n=6) and facto union (n=25) must be pooled as "other" or omitted with the n stated; individual non-Portuguese nationalities (mostly n < 40, several n=1–3) must be pooled as "non-Portuguese" (n=110); special-needs (n=51) is reportable but only with its n beside it. Every fairness rate is reported with its n, never a bare percentage.

### 1.5 Probe-measured signals (the gate — what the data can actually answer)

Dropout rate by signal, computed from the downloaded file:

| Signal | Dropout rate | Reading |
|---|---|---|
| 1st-sem approved = 0 (n=718) vs > 0 (n=3,706) | **79.4%** vs 23.0% | Strongest early signal: approving zero units in semester 1 |
| 2nd-sem grade = 0 (n=870) | **83.6%** | Students with no 2nd-semester grade almost always drop out |
| Tuition not up to date (n=528) | **86.6%** vs 24.7% | Strongest socio-economic signal |
| Debtor (n=503) | **62.0%** vs 28.3% | Financial strain tracks dropout |
| Age 25+ (n=1,138) | **~55%** vs 21.0% (17–19) | Older entrants drop out far more often |
| Scholarship holder (n=1,099) | **12.2%** vs 38.7% | Scholarship tracks much lower dropout |
| Gender | M 45.1% vs F 25.1% | A 20-point gap — the headline fairness finding to test, not to explain away |

**Reading the gate:** the roadmap's two asks are both answerable — dropout signals exist at enrolment (age, scholarship, debtor, tuition) and strengthen sharply after semester 1 (approved units, grade) — and the fairness test has real material: the gender gap (20 points), the age gap (21% vs ~55%), and the scholarship/debtor gaps are large enough to measure with the classification metrics in §2. **Honesty rule (same as Day 25's G2 rule):** 1st/2nd-semester performance is measured after enrolment, so a model using it is an **early-warning** tool, not an enrolment-time forecast; an enrolment-only variant (no semester features) is reported alongside so a reader can see what is knowable at enrolment.

## 2. Definitions (roadmap entry only — no models beyond what is defined here)

Reference: `data.csv` as downloaded 2026-12-03. Unit of analysis: **student** (4,424 rows, one file, no merge).

### 2.1 Outcome definitions

- **Target** `Target` — `Dropout` / `Enrolled` / `Graduate`, status at the end of the normal duration of the course.
- **Binary risk indicator** `dropout = 1 if Target == "Dropout" else 0` — the risk indicator model predicts this. Base rate 32.12%. The three-class task is reported alongside (confusion matrix over all three classes) so the `Enrolled` (censored) group is never silently folded into "success" without saying so.
- **Risk bands for display** (planner fixes thresholds; suggested starting point from the probe): low < 20%, medium 20–50%, high > 50% predicted dropout probability. Bands are descriptive labels on a probability, not a decision.

### 2.2 Classification (roadmap core skill: classification — the "risk indicator model")

- **Task:** predict `dropout` (binary) from enrolment-time variables plus, in the full variant, 1st/2nd-semester performance. `Target` itself is never a feature.
- **Models (exactly two, both standard, both reproducible):** logistic regression and a decision tree (max_depth=3, for interpretability). **No model beyond these two** — the roadmap entry is a risk indicator, not a production prediction system.
- **Evaluation:** stratified 80/20 train/test split, `random_state=42`; report accuracy, precision, recall, F1 for the **dropout class** (the class that matters for intervention), and ROC-AUC. The dropout class is the minority (32.12%) — report per-class metrics, never accuracy alone. Report the three-class confusion matrix too.
- **Variants:** (a) enrolment-only features (no semester performance) and (b) full features (with 1st/2nd-semester performance). The gap between them is itself a finding: how much earlier warning the semester data adds.
- **Statistical inference (roadmap core skill):** chi-square test of independence for dropout vs each binary group (gender, scholarship, debtor, tuition, displaced, international) with Cramér's V; group dropout rates with 95% confidence intervals (Wilson interval); report n beside every rate.

### 2.3 Fairness testing (roadmap: "test fairness across groups")

- **Groups tested:** gender, age band (17–19 / 20–24 / 25–29 / 30+), scholarship holder, debtor, tuition up to date, displaced, daytime/evening, international — only groups with n ≥ 30 per level (see §1.4 thin-cell rule).
- **Metrics:** per-group dropout rate (observed), per-group predicted-risk rate, per-group recall (true-positive rate) for the dropout class, and the gaps: demographic-parity difference (max − min predicted-positive rate across groups) and equal-opportunity difference (max − min dropout-class recall across groups). Each metric reported with the group n.
- **Framing:** fairness results are descriptive disparities in the data and in the model — they show where the indicator performs differently, not why. No causal claim about any group. The ethics sheet (§5) carries the interpretation limits.

### 2.4 Dashboard scope (roadmap deliverable: risk indicator model + ethics and limitations sheet)

- One Streamlit dashboard: KPI row (n, dropout rate, enrolled share, graduate share), target distribution, dropout rate by signal (semester performance, tuition, age), fairness panel (per-group observed vs predicted rates + recall gaps, with n), classifier panel (confusion matrices + per-class metrics for both models and both feature variants), risk-band table (flagged students with their risk factors — no names exist in the data), ethics and limitations sheet, footer attribution.

## 3. Fetch plan for the coder (one file, no API key, no pacing)

| Step | Detail |
|---|---|
| Download | `GET https://archive.ics.uci.edu/static/public/697/data.csv` (495,642 B, md5 `9471116fe2990555ad12ecb543b3f792`), one request, no key |
| Do NOT use | The static zip (different format — semicolon-separated, different header casing, trailing tab in one header; §1.2 trap) |
| Encoding | UTF-8 with BOM — read with `encoding="utf-8-sig"`; comma-separated |
| Raw file committed | `data/raw/data.csv` (495,642 B, as downloaded, byte-identical) — inside the data rule |
| Processed | `students.csv` (4,424 rows, one row per student), per-group summaries, classifier results |
| Cache / offline | Pipeline supports `--offline` / `--use-cache` to rebuild processed data from the committed raw file with no network. `data_source.json` records download date, URL, file md5, row count, `synthetic: false` |
| Reproducibility | The file md5 is recorded; a re-download must match it or the mismatch is reported, not silently accepted |

## 4. Synthetic fallback (only if UCI is unreachable at build time)

- **Trigger:** the direct `data.csv` URL returns a non-200 on every attempt (the probe returned 200, so this is a contingency only).
- **Parameters:** seed **42**; 4,424 synthetic rows with the same 37 columns, generated to mirror the probed distributions (Target 32.12% Dropout / 17.95% Enrolled / 49.93% Graduate; Gender F 2,868 / M 1,556; scholarship 1,099 yes; debtor 503 yes; tuition not up to date 528; age bands 1,952 / 1,334 / 427 / 711; 1st-sem approved = 0 for 718 rows with ~79% dropout; tuition-not-up-to-date rows with ~87% dropout). Counts must be internally consistent (dropout rates match the generated Target values; group sizes match the probed counts).
- **Labelling:** file `data/raw/data_synthetic.csv`, same schema as the real file; `data_source.json` records `synthetic: true` + `seed: 42`; README + dashboard carry a visible "synthetic fallback data" label. The synthetic file must **never overwrite** the real raw file.
- **Honesty rule:** synthetic rows are illustrative magnitudes for this project — no real student records are copied from any other source; the probed distributions in §1.3–§1.5 are the reference the synthetic values are calibrated against, and the README must say the numbers are synthetic.

## 5. Limitations and ethics (the roadmap's deliverable: ethics and limitations sheet)

1. **One Portuguese higher-education institution, one dataset (created 2021).** Consequence: nothing here generalises to other countries, institutions, or years. The dashboard is a case study of 4,424 students at one institution, not "why students drop out".
2. **`Enrolled` is a censored outcome** (still enrolled at the end of the normal course duration — 17.95%). Consequence: the binary dropout indicator folds `Enrolled` in with `Graduate` as "not dropout"; the three-class view must be shown alongside so that folding is visible, not hidden.
3. **Semester performance is measured after enrolment.** Consequence: the full-feature model is an early-warning tool, not an enrolment-time forecast; the enrolment-only variant shows what is knowable at enrolment.
4. **Macro variables (unemployment, inflation, GDP) have only 9–10 distinct values** across all rows. Consequence: they are cohort-level context, not per-student measurements; do not present them as personal risk factors.
5. **Group gaps are descriptive, not causal.** Consequence: the gender gap (M 45.1% vs F 25.1%), the age gap, and the scholarship/debtor gaps describe who drops out more often in this data; they do not show why, and must never be used to penalise, screen, or stereotype a student. The risk indicator is a prompt for support, not a judgement.
6. **Thin groups must not carry a rate.** Consequence: marital-status widower (n=4), legally separated (n=6), facto union (n=25) and single non-Portuguese nationalities are pooled or omitted with n stated (§1.4).
7. **The data contains no names, no student identifiers, and no contact details** — only anonymised demographic, socio-economic and academic attributes. No personal data beyond the published anonymised attributes is used. A risk score must never be attached to an identifiable student from this project.
8. **No causal identification.** Consequence: every finding is an association; the ethics sheet states the indicator's purpose (early support) and its limits, and the dashboard asks what support a flagged student may need — it does not prescribe action against any student.

## 6. Data terms / attribution

- UCI Machine Learning Repository: https://archive.ics.uci.edu — dataset 697, DOI 10.24432/C5MC89, licensed under **CC BY 4.0**. Cite Realinho, V., Martins, M. V., Machado, J., & Baptista, L. (2021), "Early prediction of student's performance in higher education: a case study", Trends and Applications in Information Systems and Technologies (WorldCIST 2021).
- Attribution line (README + `data/README.md` + dashboard footer): "Data: UCI Machine Learning Repository, Predict Students' Dropout and Academic Success dataset (Realinho, Martins, Machado & Baptista, 2021), DOI 10.24432/C5MC89, downloaded 2026-12-03. Students enrolled in undergraduate degrees at one higher-education institution in Portugal."
- The dataset contains no names, no student identifiers, and no contact details — only anonymised demographic and school attributes. No personal data beyond the published anonymised attributes is used.

## 7. Verification status

- [x] Download URL confirmed live 2026-12-03 (HTTP 200, 495,642 B, md5 `9471116fe2990555ad12ecb543b3f792`).
- [x] Landing page + API metadata confirmed live (both HTTP 200; API: `num_instances: 4424`, `num_features: 36`, `target_col: ["Target"]`, `has_missing_values: "no"`, DOI 10.24432/C5MC89).
- [x] Row counts verified from the file: 4,424 rows, 37 columns; Target Graduate 2,209 / Dropout 1,421 / Enrolled 794; binary dropout 32.12%.
- [x] No missing values; 0 exact duplicate rows; no student-ID column — single file, no merge, so row count = student count.
- [x] Totals recomputed from the file (1,421 + 794 + 2,209 = 4,424; 1,421/4,424 = 32.12%).
- [x] Zip-format trap caught: the static zip's `data.csv` is semicolon-separated with different header casing and a trailing-tab header — the coder must use the direct `data.csv`.
- [x] Probe signals computed: 1st-sem approved = 0 → 79.4% dropout; tuition not up to date → 86.6%; 2nd-sem grade = 0 → 83.6%; age 25+ → ~55%; scholarship → 12.2% vs 38.7%; gender M 45.1% vs F 25.1%.
- [x] Fairness groups verified with counts (§1.4); thin-cell rule set (n < 30: pool or omit).
- [x] College Scorecard rejected on a live probe (HTTP 403 without a key) + institution-level aggregates only; Census rejected (HTTP 302 on probe) + geography-level aggregates only. No fetch of either is needed; the planner must not re-open this.
- [ ] The classifier's exact test metrics are **not** probe-measured — the coder trains and reports them; the probe's signal rates are the sanity reference (a model far below the 1st-sem-approved signal's implied separation would be re-checked once).
- [ ] Licence confirmed as CC BY 4.0 from the landing page text; the coder reproduces the attribution line verbatim (§6).

## 8. Handoff to the planner

**What was produced:** this brief (`research_brief.md`); probe artefacts at `~/workspace/day26_probe/` (log, API JSON, landing HTML, `data.csv` + zip copies).
**Verified numbers:** direct `data.csv` HTTP 200, 495,642 B, md5 `9471116fe2990555ad12ecb543b3f792`; 4,424 rows/students, 37 columns; Target Graduate 2,209 (49.93%) / Dropout 1,421 (32.12%) / Enrolled 794 (17.95%); 0 missing, 0 duplicates; 1st-sem approved = 0 → 79.4% dropout (n=718); tuition not up to date → 86.6% (n=528); gender M 45.1% (n=1,556) vs F 25.1% (n=2,868); age 25+ → ~55%; scholarship 12.2% vs 38.7%.
**Known gaps / defects:** (1) the static zip's CSV is a different format (semicolon, different headers, trailing tab) — the plan must fix the direct-`data.csv` download and the `utf-8-sig` encoding; (2) College Scorecard/Census rejected on probed grounds (§1.1) — do not re-open; (3) classifier metrics not yet measured — coder's job; (4) thin groups (marital widower n=4, legally separated n=6, facto union n=25; single nationalities n=1–3) must be pooled/omitted per §1.4 — the plan must fix the pooling rule before the coder starts.
**Next role's first step:** planner fixes in the plan (a) the direct-`data.csv` fetch + `utf-8-sig` encoding, (b) the thin-group pooling rule from §1.4, and (c) the two classifier variants (enrolment-only vs full) and the fairness metrics from §2.3, BEFORE the coder starts.
