# Day 26 — Student Dropout Risk Explorer: Build Plan

**Status:** FROZEN — planner, 2026-12-03.
**Source:** roadmap entry (Education, Phase 2, Days 16–30) +
`research_brief.md`. No extra web searches. Describe only what the
roadmap lists: model dropout signals using public/anonymized student
records and test fairness across groups; deliverable is a risk
indicator model with an ethics and limitations sheet. Core skills per
the roadmap: SQL, statistical inference, classification, dashboards.
Suggested data: UCI student datasets; College Scorecard; Census
(brief §1.1: College Scorecard and Census considered-and-rejected on
documented grounds — key required / aggregate-only — do not re-open).
No models, features, or analyses beyond the roadmap entry and the
brief's definitions (§2).

## 0. Mandatory thin-cell sanity check (read first)

**Rule fixed by this plan (brief §1.4): do not report a dropout rate
for any group with n < 30 — pool the thin level or omit it with the
n stated. Every fairness rate is reported with its n, never a bare
percentage.**

Unlike Day 23 (whose ≥50 rule collapsed a model) and Day 25 (which
rejected every threshold because it would delete real levels), this
plan ADOPTS the brief's n < 30 rule — but only after checking it
against **every** grouping the analysis uses, from brief §1.4 and the
planner's own recomputation on the probe copy of the downloaded file.
The check passes for every fairness grouping; the rule deletes
nothing from the fairness panel and only pools thin descriptive
levels:

| Grouping | Smallest cell | n | vs n ≥ 30 |
|---|---|---|---|
| gender (F / M) | M | 1,556 | pass |
| age band (4 bands) | 25–29 | 427 | pass |
| scholarship holder | yes | 1,099 | pass |
| debtor | yes | 503 | pass |
| tuition up to date | no | 528 | pass |
| displaced | no | 1,998 | pass |
| daytime/evening | evening | 483 | pass |
| international | yes | 110 | pass |
| special needs | yes | 51 | pass (report with n) |
| marital status, pooled | other (widower 4 + facto union 25 + legally separated 6) | 35 | pass |
| nationality, pooled | non-Portuguese | 110 | pass |
| course (17 courses) | code 33 | 12 | **FAIL — omitted, n stated** |
| chi-square 2×2 tables | min expected cell (dropout × special needs) | 16.4 | above the usual ≥5 — no table collapsed |

**Check result: the n < 30 rule is SAFE for all 8 fairness groupings
and for special needs.** It pools exactly three thin marital-status
levels into "other" (n=35) and all 20 non-Portuguese nationalities
into "non-Portuguese" (n=110), and it omits exactly one course
(code 33, n=12) from the course rate table, with its n stated. No
fairness grouping loses a level; no chi-square table is collapsed
(smallest expected cell 16.4). The coder must NOT invent any other
threshold, and must NOT apply n < 30 to hide a level that passes it.
In test scope (n=885) the rule is applied to test-set cells
separately: international-yes (≈22) and special-needs-yes (≈10)
fall below 30 there and are omitted from test-scope fairness with
their n stated (§3.2).

Two related guards, also frozen here (they are NOT group-exclusion
rules):

- **Marital-status coding is fixed (planner caught this — see §12):**
  the file codes `Marital Status` as 1=single, 2=married, 3=widower,
  4=divorced, 5=facto union, 6=legally separated. Pooled levels:
  single 3,919 · married 379 · divorced 91 · other 35 (widower 4 +
  facto union 25 + legally separated 6). A coder mapping code 3 to
  "divorced" would silently mislabel 4 widowers as divorced and
  91 divorced students as "other" — a test pins the pooled counts
  (3,919 / 379 / 91 / 35).
- **`Enrolled` is a censored outcome, never silently folded into
  "success"** (brief §1.2/§5.2): 794 students (17.95%) were still
  enrolled at the end of the normal course duration. The binary
  dropout indicator folds `Enrolled` in with `Graduate` as "not
  dropout", and the three-class confusion matrix is reported
  alongside every binary metric so that folding is visible, not
  hidden.

## 1. Problem

For students at one higher-education institution in Portugal, which
signals available at enrolment — and after the first two semesters —
are associated with dropping out, and does the risk indicator treat
student groups fairly? The questions this day answers:

1. Which enrolment-time signals (age, scholarship, debtor, tuition,
   gender) are associated with dropout, and how large are the gaps
   (group rates with 95% CIs, chi-square + Cramér's V)?
2. How much stronger do the signals get after semester 1 and 2
   (approved units, grades) — and what is knowable at enrolment
   alone (enrolment-only variant vs full variant)?
3. Can dropout be classified from these signals, how well, and for
   which class does the model actually work (per-class dropout
   metrics, never accuracy alone)?
4. Does the indicator perform differently across groups (gender,
   age band, scholarship, debtor, tuition, displaced,
   daytime/evening, international, special needs) — and where are
   the gaps (demographic-parity and equal-opportunity differences)?
5. Which students does the indicator flag as high-risk, on what
   evidence, and what support questions should that flag prompt —
   never a judgement against a student?

## 2. Audience / decision-maker

A university student-support officer, counsellor, or education
analyst deciding where to focus limited early-support time — which
students to check in with first, and whether the tool they use to
pick those students is itself fair. This is an analytics prototype
on 2021 data from one Portuguese higher-education institution — a
case study of 4,424 students, not a general claim about why students
drop out. Every chart is labelled with its n and its scope; every
association is "associated with", never "causes"; the risk flag
prompts support questions, it never prescribes action against a
student, and the ethics and limitations sheet travels with every
number.

## 3. Data

- Source: UCI Machine Learning Repository, dataset 697 "Predict
  Students' Dropout and Academic Success" (Realinho, Martins,
  Machado & Baptista, 2021), DOI 10.24432/C5MC89, CC BY 4.0,
  downloaded 2026-12-03 (brief §1). No key, no login, no rate
  limit observed.
- **Direct `data.csv` ONLY — the coder downloads
  `https://archive.ics.uci.edu/static/public/697/data.csv`
  (495,642 bytes, md5 `9471116fe2990555ad12ecb543b3f792`), NOT the
  static zip.** The zip's `data.csv` is a different format
  (semicolon-separated, different header casing, a trailing tab in
  one header — brief §1.2 trap). A re-download whose md5 does not
  match is reported, never silently accepted.
- **Encoding: UTF-8 with BOM — read with `encoding="utf-8-sig"`,
  comma-separated.** Reading with plain `utf-8` leaves a BOM on
  the first header (`Marital Status`); reading the zip version
  would need `;` and different headers. A test pins the header
  list and the md5.
- **Scope — FROZEN: 4,424 rows = 4,424 students, 37 columns
  (36 features + `Target`), single file, no merge, no student-ID
  column, 0 missing values, 0 exact duplicate rows.** Target:
  Graduate 2,209 (49.93%), Dropout 1,421 (32.12%), Enrolled 794
  (17.95%). Binary dropout (Dropout vs Graduate + Enrolled):
  1,421 vs 3,003 (base rate 32.12%).
- **Fetch plan:** one `GET` of the direct `data.csv`; verify the
  md5 matches the brief's value or report the mismatch, never
  silently accept a different file; write the raw file
  byte-identical to the download. Pipeline supports `--live |
  --offline | --use-cache`. Offline run must not rewrite
  `data_source.json` when a live record exists (Days 2/6 lesson)
  and must reproduce the processed files byte-identically from
  the committed raw.
- **Synthetic fallback (brief §4, seed 42) ONLY to clearly-marked
  synthetic files, never overwriting real data:** trigger is the
  direct `data.csv` URL returning non-200 on every attempt. File
  `data/raw/data_synthetic.csv`, same 37-column schema, 4,424
  rows calibrated to the probed distributions (brief §4);
  `data_source.json` records `synthetic: true` + `seed: 42`;
  README + dashboard carry a visible "synthetic fallback data"
  label. The probe returned 200, so this is a contingency only.
- **Attribution everywhere:** "Data: UCI Machine Learning
  Repository, Predict Students' Dropout and Academic Success
  dataset (Realinho, Martins, Machado & Baptista, 2021), DOI
  10.24432/C5MC89, downloaded 2026-12-03. Students enrolled in
  undergraduate degrees at one higher-education institution in
  Portugal."
- **Known gaps from the researcher (carried, not repaired here):**
  College Scorecard / Census rejected on documented grounds
  (brief §1.1) — do not re-open; classifier metrics not yet
  measured — the coder trains and reports them; the probe's
  signal rates are the sanity reference (a model far below the
  1st-sem-approved signal's implied separation would be
  re-checked once).

### 3.1 Definitions (copied from brief §2 — the coder implements these exactly)

Unit of analysis: **student** (4,424 rows, one file, no merge).

**Outcome.** `Target` — `Dropout` / `Enrolled` / `Graduate`,
status at the end of the normal duration of the course.
**Binary risk indicator** `dropout = 1 if Target == "Dropout"
else 0` — base rate 32.12%. The three-class confusion matrix is
reported alongside every binary result so the `Enrolled`
(censored) group is never silently folded into "success".

**Risk bands — FIXED by this plan (brief §2.1 suggested starting
point):** low < 20%, medium 20–50%, high > 50% predicted dropout
probability, from the **primary model: logistic regression, full
variant, re-trained on all 4,424 students** (`random_state=42`).
Bands are descriptive labels on a probability, not a decision.

**At-risk rule — FIXED by this plan:** `at_risk = predicted
dropout probability > 0.50` (the high band) from the primary
model. **Planner's reference yield (recomputed from the probe
copy — the coder recomputes it, never copies it): 1,221 / 4,424 =
27.60% flagged as high-risk; observed dropout rate among the
flagged 88.12%** (low band 2,579 students, 5.74% observed
dropout; medium band 624, 31.57%). The flag is the shipped
indicator's output on the full cohort; the test-set classifier
metrics (§3.1, below) are the generalisation evidence, and the
in-sample nature of the flag is stated in the ethics sheet. If the
coder's flagged count differs from 1,221, re-check the
split/seed/feature list once before trusting it — the re-train is
deterministic, so a mismatch is a bug, not noise.

**Risk factors (deterministic labels on each flagged student's own
row — descriptive, never causal).** Each fires only when its
condition holds; a flagged student carries the factors that apply
to them:
- `no_sem1_approved` — Curricular units 1st sem (approved) = 0
- `no_sem2_grade` — Curricular units 2nd sem (grade) = 0
- `tuition_not_up_to_date` — Tuition fees up to date = 0
- `debtor` — Debtor = 1
- `age_25_plus` — Age at enrollment ≥ 25
- `no_scholarship` — Scholarship holder = 0
- `evening_attendance` — Daytime/evening attendance = 0
The dashboard shows the flagged table with these factors; it asks
what support a flagged student may need — it does not prescribe
action against any student.

**Feature lists — FIXED by this plan (brief §2.2 defines the
variants; the plan fixes the exact columns).**
- **Enrolment-only (21 features):** Marital Status (pooled, §0),
  Application mode, Application order, Course, Daytime/evening
  attendance, Previous qualification, Previous qualification
  (grade), Nacionality (pooled: Portuguese / non-Portuguese),
  Mother's qualification, Father's qualification, Mother's
  occupation, Father's occupation, Admission grade, Displaced,
  Educational special needs, Debtor, Tuition fees up to date,
  Gender, Scholarship holder, Age at enrollment, International.
- **Full (+12 semester features = 33 features):** the 21 above
  plus Curricular units 1st sem (credited, enrolled,
  evaluations, approved, grade, without evaluations) and
  Curricular units 2nd sem (same 6).
- **Excluded from BOTH variants:** the three macro variables
  (Unemployment rate, Inflation rate, GDP) — cohort-level context
  with only 9–10 distinct values across all rows, not per-student
  measurements (brief §1.2/§5.4); they must not be presented as
  personal risk factors and must not enter either model.
  `Target` itself is never a feature.
- **Preprocessing (fixed):** one-hot encode the 9 nominal
  categoricals (marital_pooled, Application mode, Course,
  Previous qualification, nationality_pooled, Mother's/Father's
  qualification, Mother's/Father's occupation;
  `OneHotEncoder(handle_unknown="ignore")`); standardise ALL
  numeric features (`StandardScaler`) for logistic regression
  (the tree uses the same pipeline — scaling is harmless there).
  One `ColumnTransformer` + `Pipeline` per model, so train and
  predict can never drift apart.

**Statistical inference (roadmap core skill).**
- **Group dropout rates with 95% Wilson confidence intervals**
  for every grouping in §4's `summaries.csv`, with n beside every
  rate. Planner's reference values (combined, coder recomputes):
  gender F 25.10% [23.55, 26.72] (n=2,868) vs M 45.05% [42.59,
  47.53] (n=1,556); age 17–19 20.95% [19.21, 22.81], 20–24
  28.56% [26.20, 31.04], 25–29 57.61% [52.88, 62.21], 30+
  54.15% [50.47, 57.78]; scholarship yes 12.19% [10.39, 14.26]
  vs no 38.71% [37.07, 40.37]; debtor yes 62.03% [57.71, 66.16]
  vs no 28.28% [26.90, 29.71]; tuition no 86.55% [83.38, 89.20]
  vs yes 24.74% [23.41, 26.12]; 1st-sem approved = 0 → 79.39%
  [76.28, 82.19] (n=718) vs > 0 → 22.96%; 2nd-sem grade = 0 →
  83.56% [80.95, 85.88] (n=870) vs > 0 → 19.53%.
- **Chi-square test of independence** for dropout vs each binary
  group (gender, scholarship, debtor, tuition, displaced,
  daytime/evening, international, special needs) and vs age band
  (4×2 table), with Cramér's V. Planner's reference values
  (coder recomputes; tolerance ±0.01 on V, re-check once if
  beyond): tuition χ²=814.76, p=3.3e-179, V=0.429; age band
  χ²=404.91, p=1.9e-87, V=0.303; scholarship χ²=266.32,
  p=7.2e-60, V=0.245; debtor χ²=232.83, p=1.4e-52, V=0.229;
  gender χ²=184.08, p=6.2e-42, V=0.204; displaced χ²=50.87,
  p=9.9e-13, V=0.107; daytime/evening χ²=28.67, p=8.6e-08,
  V=0.080; **international χ²=0.47, p=0.49, V=0.010 — not
  significant; special needs χ²=0.03, p=0.85, V=0.003 — not
  significant.** Both non-findings are reported plainly, never
  hidden. Smallest expected cell 16.4 (special needs) — above the
  usual ≥5 rule, so no table is collapsed.
- **No causal claims anywhere.**

**Classification (roadmap core skill — exactly two models).**
- **Task:** predict `dropout` (binary) from the feature lists
  above. `Target` itself is never a feature.
- **Models:** logistic regression (`max_iter=1000`) and decision
  tree (`max_depth=3`, for interpretability). **No model beyond
  these two.** Stratified 80/20 train/test split,
  `random_state=42` (test n=885, dropout in test 284). Report
  accuracy, precision, recall, F1 **for the dropout class**
  (minority, 32.12%), and ROC-AUC. Never accuracy alone.
  Report the three-class confusion matrix for the logistic
  regression full variant too.
- **Variants:** (a) enrolment-only and (b) full. The gap between
  them is itself a finding: how much earlier warning the
  semester data adds.
- **Planner's reference values** (sanity check for the coder —
  recompute, do not copy; if any metric differs by more than
  0.01, re-check the split/seed/feature list once before trusting
  it): test n=885, dropout in test 284. LR enrolment-only: acc
  0.801, dropout-precision 0.770, dropout-recall 0.542,
  dropout-F1 0.636, AUC 0.834 (tn 555, fp 46, fn 130, tp 154).
  LR full: acc 0.893, precision 0.883, recall 0.768, F1 0.821,
  AUC 0.929 (tn 572, fp 29, fn 66, tp 218). DT enrolment-only:
  acc 0.772, precision 0.860, recall 0.345, F1 0.492, AUC 0.776
  (tn 585, fp 16, fn 186, tp 98). DT full: acc 0.860, precision
  0.828, recall 0.711, F1 0.765, AUC 0.892 (tn 559, fp 42, fn
  82, tp 202). Three-class confusion (LR full, rows true
  Dropout / Enrolled / Graduate, columns predicted):
  [[214, 31, 39], [43, 61, 55], [17, 20, 405]] — note the
  `Enrolled` class is the hardest to separate (61/159 correct),
  which is expected for a censored outcome.
- **Honesty rule (brief §1.5):** 1st/2nd-semester performance is
  measured after enrolment, so the full model is an
  **early-warning** tool, not an enrolment-time forecast. The
  enrolment-only variant shows what is knowable at enrolment.
  State this beside every classifier number.
- **Shipped indicator:** after evaluation, the primary model (LR
  full) is re-trained on all 4,424 students (`random_state=42`)
  and that fitted model produces the risk bands and the
  `at_risk.csv` flag. No serialised model file is committed:
  the model is re-trained in-memory from the CSVs, so the flag
  is always reproducible from the committed data.

**SQL (roadmap core skill — this day DOES use SQL).**
- The students table is loaded into a SQLite database,
  `data/processed/students.sqlite`, table `students` (4,424 rows,
  41 columns: the 37 source columns + `dropout` + `age_band` +
  `marital_pooled` + `nationality_pooled`). The notebook runs
  four canonical SQL queries live against this database and the
  pipeline verifies the SQL results match the CSV summaries
  exactly:
  1. `SELECT Target, COUNT(*) FROM students GROUP BY Target` —
     target distribution.
  2. `SELECT Gender, COUNT(*), AVG(dropout) FROM students GROUP
     BY Gender` — dropout rate by gender.
  3. `SELECT "Scholarship holder", COUNT(*), AVG(dropout) FROM
     students GROUP BY "Scholarship holder"` — dropout rate by
     scholarship.
  4. `SELECT age_band, COUNT(*), AVG(dropout) FROM students
     GROUP BY age_band ORDER BY age_band` — dropout rate by age
     band.
- The DB is committed (small: ~4,424 rows; must stay under
  1 MB). The app reads the CSVs; the notebook reads the DB for
  the SQL section and the CSVs elsewhere. No other storage format
  is used.

### 3.2 Fairness testing design (roadmap: "test fairness across groups")

Fairness testing is core to this day, not an afterthought — it
shapes the file tree (`src/fairness.py`, `fairness.csv`), the
dashboard (a dedicated fairness panel), and the ethics sheet.

**Groups tested (9 groupings):** gender, age band (17–19 / 20–24 /
25–29 / 30+), scholarship holder, debtor, tuition up to date,
displaced, daytime/evening, international — the 8 in brief §2.3 —
plus educational special needs (n=51, reportable with its n in full
scope; see the test-scope note below). Marital status and
nationality enter only in their pooled forms (§0) and are reported
descriptively in `summaries.csv`, not as fairness-gap groupings.

**Metrics (per model × variant × scope × grouping × level, each
with its group n):**
- per-group observed dropout rate (with 95% Wilson CI);
- per-group predicted-risk rate — share of the group predicted
  dropout (predicted probability > 0.50) by that model;
- per-group recall (true-positive rate) for the dropout class;
- **demographic-parity difference** — max − min predicted-positive
  rate across the levels of a grouping;
- **equal-opportunity difference** — max − min dropout-class
  recall across the levels of a grouping.

**Scopes (fixed by this plan — brief §2.3 does not scope them):**
- **Full scope (primary):** the model re-trained on all 4,424
  students, scored on the full cohort — this describes the shipped
  indicator as it will be used. Every level has n ≥ 30 (§0 check),
  so every rate is reported.
- **Test scope (held-out cross-check):** the same metrics on the
  885-student test set, for the groupings whose test-set cells are
  all ≥ 30. International-yes (≈22 in test) and
  special-needs-yes (≈10 in test) fall below 30 and are omitted
  from test scope with their n stated — the coder confirms the
  exact test counts. The dashboard shows the full-scope panel
  with the test-scope gaps beside it where available.

**Planner's reference values (full scope, primary model LR full —
coder recomputes; tolerance ±0.01 on the gaps):** gender
demographic-parity difference 0.199 (predicted-positive rate F
20.6% vs M 40.5%), equal-opportunity difference 0.071 (dropout
recall F 72.2% vs M 79.5%); age band parity 0.388, opportunity
0.271 (recall 17–19: 60.4% vs 30+: 87.5%); scholarship parity
0.269, opportunity 0.268 (recall yes 51.5% vs no 78.3%);
tuition parity 0.721, opportunity 0.322 (recall no 97.6% vs yes
65.5%); debtor parity 0.400, opportunity 0.163. The headline
reading: the indicator's *predicted-positive* rates track the
observed gaps closely (that is what the model was trained to do),
while its *recall* gaps are smaller for gender (0.071) than for
age (0.271) and scholarship (0.268) — the panel reports both gaps
side by side and never collapses them into one number.

**Framing (fixed):** fairness results are descriptive disparities
in the data and in the model — they show where the indicator
performs differently, not why. No causal claim about any group.
A gap is never presented as proof of bias in the institution, and
never as a reason to penalise, screen, or stereotype a student.
The ethics sheet (§7) carries the interpretation limits.

**Minimum-cell rule:** n < 30 → pool or omit with the n stated,
applied per scope (§0). No fairness rate is ever reported without
its n. Course 33 (n=12) is omitted from the course rate table
with its n stated; it is not a fairness grouping.

## 4. File tree (exact)

```
day-26-student-dropout-risk-explorer/
├── README.md  requirements.txt  .gitignore  LICENSE  pyproject.toml
├── .pre-commit-config.yaml
├── research_brief.md  plan.md
├── ETHICS_AND_LIMITATIONS.md
├── checkpoint-stage1-researcher.md  checkpoint-stage2-planner.md
├── checkpoint-stage3-coder.md  checkpoint-stage4-tester.md
├── checkpoint-stage5-optimizer.md  checkpoint-stage6-publisher.md
├── coder_handoff.md  test_report.md  optimizer_handoff.md
├── publisher_handoff.md
├── data/
│   ├── README.md
│   ├── data_source.json
│   ├── raw/
│   │   ├── data.csv  (4,424 rows, as downloaded, 495,642 B)
│   │   └── (only if UCI unreachable: data_synthetic.csv,
│   │        git-ignored, seed 42, clearly labelled)
│   └── processed/
│       ├── students.csv
│       ├── summaries.csv
│       ├── inference.csv
│       ├── classifier_metrics.csv
│       ├── fairness.csv
│       ├── risk_bands.csv
│       ├── at_risk.csv
│       └── students.sqlite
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
│       ├── 01_target_distribution.png
│       ├── 02_signals.png
│       ├── 03_fairness.png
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

**FROZEN processed-file list:** the 7 CSVs above plus
`students.sqlite` plus `data/data_source.json` are the complete
processed set. No file is added after the first pipeline run — if
a chart or the app needs a number, it reads one of these files.
The pipeline writes the first three CSVs + the DB +
`data_source.json`; `classify.py` / `fairness.py` write the
remaining four CSVs (they need the trained models).

- `data/processed/students.csv` — 4,424 rows, one per student.
  Columns: the 37 source columns + `dropout` (int 0/1) +
  `age_band` (17–19 / 20–24 / 25–29 / 30+) + `marital_pooled`
  (single / married / divorced / other) + `nationality_pooled`
  (Portuguese / non-Portuguese) = 41 columns.
- `data/processed/summaries.csv` — one row per group level:
  columns `grouping, level, n, dropout_rate, ci_low, ci_high,
  dropouts`. Groupings: gender, age_band, scholarship, debtor,
  tuition, displaced, daytime_evening, international,
  special_needs, marital_pooled, nationality_pooled, course
  (16 courses; code 33 omitted, n=12 stated in
  `data/README.md`), sem1_approved_zero, sem2_grade_zero.
- `data/processed/inference.csv` — one row per test: columns
  `test, grouping, statistic, p_value, effect_size,
  effect_label, note`. Tests: chi-square for the 8 binary groups
  + age band (9 rows).
- `data/processed/classifier_metrics.csv` — one row per
  (model, variant): columns `model, variant, n_test,
  n_dropout_test, accuracy, precision_dropout, recall_dropout,
  f1_dropout, roc_auc, tn, fp, fn, tp`. Models:
  logistic_regression, decision_tree (max_depth=3). Variants:
  enrolment-only, full.
- `data/processed/fairness.csv` — one row per (model, variant,
  scope, grouping, level): columns `model, variant, scope,
  grouping, level, n, observed_rate, ci_low, ci_high,
  predicted_positive_rate, recall_dropout`. Scopes: full, test.
  The two gap metrics live in the same file as extra columns
  `demographic_parity_diff, equal_opportunity_diff` (repeated
  per row of a grouping, so the gaps are readable from the CSV
  alone). Test-scope rows for international-yes and
  special-needs-yes are absent, with the omission recorded in
  `data/README.md`.
- `data/processed/risk_bands.csv` — one row per band: columns
  `band, n, observed_dropout_rate, threshold_low,
  threshold_high`. Bands: low (<20%), medium (20–50%), high
  (>50%), from the primary model re-trained on all data.
  Reference: low 2,579 / 5.74%; medium 624 / 31.57%; high 1,221
  / 88.12%.
- `data/processed/at_risk.csv` — the flagged (high-band)
  students, reference 1,221 rows: columns `predicted_probability,
  risk_band, risk_factors` (semicolon-joined factor names from
  §3.1) plus the student's own row values needed to read the
  flag (age_band, gender, scholarship, debtor, tuition,
  sem1_approved, sem2_grade, dropout). No names exist in the
  data and none are added.
- `data/processed/students.sqlite` — table `students`, 4,424
  rows, 41 columns (37 source + `dropout` + `age_band` +
  `marital_pooled` + `nationality_pooled`).
- `data/data_source.json` — download date, URL, file md5
  `9471116fe2990555ad12ecb543b3f792`, row count 4,424,
  `synthetic: false` (or `synthetic: true` + `seed: 42` when the
  synthetic fallback is used).

**No serialized model file** is committed: both classifiers are
re-trained in-memory from the CSVs at `random_state=42`, so the
metrics and the flag are always reproducible from the committed
data.

## 5. Per-file responsibilities

- `src/data_pipeline.py` — live fetch (one `GET` of the direct
  `data.csv`; verify md5 `9471116fe2990555ad12ecb543b3f792` or
  report the mismatch; read with `encoding="utf-8-sig"`, comma
  separator; write `data/raw/data.csv` byte-identical); build
  `students.csv` (4,424 rows, derived columns per §4); build
  the SQLite DB + run the 4 canonical SQL queries and verify
  them against the CSV summaries; write `summaries.csv`,
  `inference.csv` + `data_source.json`; synthetic fallback writes
  `data/raw/data_synthetic.csv` only, never overwriting the real
  raw. CLI: `--live | --offline | --use-cache`. No network in
  `--offline`. Offline run must not rewrite `data_source.json`
  when a live record exists and must reproduce the processed
  files byte-identically from the committed raw.
  `def download_csv(url: str, dest: Path) -> Path`
  `def load_raw(raw_path: Path) -> pd.DataFrame`
  `def build_processed(raw_path: Path, processed_dir: Path) -> None`
  `def build_sqlite(students: pd.DataFrame, db_path: Path) -> None`
  `def main() -> None` (argparse for the three modes).
- `src/stats.py` — pure functions; no I/O except through explicit
  arguments:
  `def wilson_ci(k: int, n: int) -> tuple[float, float]`
  (95% Wilson interval);
  `def group_rates(df: pd.DataFrame, grouping: str) -> pd.DataFrame`
  (n, dropout rate, Wilson CI per level; enforces the n < 30
  pool-or-omit rule — a level with n < 30 is never returned as a
  rate, it is returned as pooled/omitted per §0);
  `def chi_square(df: pd.DataFrame, col: str) -> dict`
  (χ², p, Cramér's V, min expected cell);
  `def age_band(age: int) -> str`
  `def marital_pooled(code: int) -> str`
  (1 single, 2 married, 4 divorced, else other);
  `def nationality_pooled(code: int) -> str`
  (1 Portuguese, else non-Portuguese);
  `def risk_factors(row: pd.Series) -> list[str]`
  (the §3.1 factor conditions that hold for the row);
  `def risk_band(probability: float) -> str`
  (low < 0.20, medium 0.20–0.50, high > 0.50).
  Every function returns a value on valid input and raises only on
  a genuinely empty frame; a single bad row never aborts a summary
  (it is counted and reported).
- `src/classify.py` — pure functions; no I/O except through
  explicit arguments:
  `def make_features(df: pd.DataFrame, variant: str) -> tuple[pd.DataFrame, pd.Series]`
  (variant `enrolment-only` or `full`; the §3.1 feature lists;
  macro variables excluded; target is dropout);
  `def make_preprocessor(n_categorical: int, n_numeric: int) -> ColumnTransformer`
  (one-hot + StandardScaler per §3.1);
  `def train_evaluate(X_train, y_train, X_test, y_test, model: str) -> dict`
  (logistic_regression `max_iter=1000` / decision_tree
  max_depth=3; accuracy, precision/recall/F1 for the dropout
  class, ROC-AUC, confusion counts tn/fp/fn/tp);
  `def split_data(X, y) -> tuple[...]` (stratified 80/20,
  `random_state=42`);
  `def fit_primary(df: pd.DataFrame) -> Pipeline`
  (logistic regression, full variant, fitted on all 4,424
  students — the shipped indicator; also writes
  `classifier_metrics.csv`, `risk_bands.csv`, `at_risk.csv` via
  the pipeline driver, not inside this module).
  No model file is written; training is in-memory only.
- `src/fairness.py` — pure functions; no I/O except through
  explicit arguments:
  `def fairness_table(df: pd.DataFrame, y_true, y_pred, proba, grouping: str, scope: str) -> pd.DataFrame`
  (per-level n, observed rate + Wilson CI, predicted-positive
  rate, dropout recall; levels with n < 30 omitted with the
  omission recorded, never silently dropped);
  `def gap_metrics(table: pd.DataFrame) -> dict`
  (demographic-parity difference, equal-opportunity difference
  for one grouping).
  The 9 groupings of §3.2; scopes `full` and `test`.
- `src/sql_queries.py` — the 4 canonical SQL queries from §3.1 as
  string constants (`SQL_TARGET_DIST`, `SQL_DROPOUT_BY_GENDER`,
  `SQL_DROPOUT_BY_SCHOLARSHIP`, `SQL_DROPOUT_BY_AGE_BAND`) +
  `def run_queries(db_path: Path) -> dict[str, pd.DataFrame]`.
  No other SQL is written anywhere — the notebook and the tests
  import these constants.
- `src/make_charts.py` — draws the 4 charts from processed CSVs
  only, to scale, legible, 1280 px wide. Every rate is shown
  with its n. `def main() -> None`.
- `src/app.py` — Streamlit dropout-risk dashboard: reads
  processed CSVs only — never the live API, never the raw file.
  Layout (§5.1): KPI row, target distribution, signals panel,
  fairness panel, classifier panel, risk-band table + risk
  factors, ethics and limitations panel (always visible), footer
  attribution; visible "synthetic fallback data" label if
  `data_source.json` says so.
- `notebooks/analysis.ipynb` — reads processed CSVs + the SQLite
  DB (SQL section only); reproduces the headline numbers and the
  4 charts inline; runs the §3.1 consistency checks (target
  counts sum to 4,424; SQL results match the CSV summaries
  exactly; flagged count 1,221 reference; classifier metrics
  within the §3.1 reference values; fairness gaps within the
  §3.2 reference values); `_find_root()` from the notebook file
  location (Day 1 lesson); also executable from a copy without
  `data/raw/` (it never touches raw).
- `ETHICS_AND_LIMITATIONS.md` — the ethics and limitations
  sheet, a first-class deliverable at the day-folder root (not
  buried in `outputs/`): the 8 items of brief §5 in full, plus
  the fairness-interpretation rules (§3.2), the purpose statement
  (early support, never judgement), and the in-sample note on the
  flag. The README links it, the dashboard renders its short
  form in a panel that is always visible, and the notebook
  reproduces it as its final section.
- `tests/conftest.py` — sys.path bootstrap (Day 17 fix: adds the
  day folder to `sys.path` so `src.*` imports resolve) + a small
  seeded synthetic fixture (test-only, clearly labelled; never
  written to `data/`).
- `tests/test_pipeline.py` — raw-file shape (4,424 rows, 37
  columns, `,` separator, `utf-8-sig` headers, 0 nulls, md5
  `9471116fe2990555ad12ecb543b3f792`), derived columns
  (dropout/age_band/marital_pooled/nationality_pooled), pooled
  counts pinned (single 3,919 / married 379 / divorced 91 /
  other 35; Portuguese 4,314 / non-Portuguese 110), course 33
  (n=12) omitted from summaries with n stated, offline
  reproducibility (byte-identical processed files from committed
  raw), `data_source.json` not clobbered by an offline run,
  target counts 2,209 / 1,421 / 794.
- `tests/test_stats.py` — Wilson CI construction (width shrinks
  with n; contains the observed rate), chi-square vs
  hand-computed values (tuition χ² ≈ 814.8, V ≈ 0.429;
  international p ≈ 0.49, special needs p ≈ 0.85 — both not
  significant), age-band boundaries, marital/nationality pooling
  (code 3 → other, code 4 → divorced), risk-band boundaries
  (0.199 low, 0.20 medium, 0.50 medium, 0.501 high), risk-factor
  conditions (each fires only on its condition).
- `tests/test_classify.py` — split is stratified 80/20 with 284
  dropout in test (n=885), both models train, metrics in [0, 1],
  dropout-recall reported (not accuracy alone), full variant
  beats enrolment-only on AUC for both models (sanity: semester
  data adds signal), no Target leakage (feature lists exclude
  Target and the three macro variables), deterministic re-train
  (same metrics on repeat), primary-model re-fit on all data
  flags 1,221 students (reference — re-check once if it differs).
- `tests/test_fairness.py` — every fairness rate carries its n;
  no level with n < 30 appears in `fairness.csv` (full or test
  scope); gaps are max − min across levels (gender parity ≈
  0.199, opportunity ≈ 0.071, full scope, LR full — tolerance
  ±0.01); test-scope omissions for international-yes and
  special-needs-yes are recorded, not silent; recall is computed
  on the dropout class only.
- `tests/test_sql.py` — DB exists, table `students` has 4,424
  rows and 41 columns, each canonical query returns the expected
  shape, SQL target counts match `students.csv` exactly
  (2,209 / 1,421 / 794), SQL dropout rates match
  `summaries.csv` exactly (gender, scholarship, age band).
- `tests/test_make_charts.py` — charts render from the processed
  CSVs (files exist, non-empty, PNG headers valid).
- `tests/test_smoke.py` — README embeds the 4 charts + dashboard
  preview + a link to `ETHICS_AND_LIMITATIONS.md`, all
  referenced files exist, no secrets in tree.
- `requirements.txt` — pinned at optimizer time to the
  venv-verified versions (pandas, numpy, matplotlib,
  scikit-learn, scipy, streamlit, requests, pytest, pytest-cov,
  jupyter, nbformat). **No new runtime dependency** — inference
  uses scipy; OLS is not used this day; statsmodels is NOT added.
  `src/requirements.txt` already forwards to it for Streamlit
  Cloud; do not list versions twice.

### 5.1 Streamlit dashboard layout (dropout-risk dashboard)

- **Header:** title, scope statement ("4,424 students at one
  Portuguese higher-education institution, 2021 data — a case
  study, not a general claim about why students drop out"),
  download date, and the brief's attribution line.
- **Controls (sidebar):** risk-band filter (all / low / medium /
  high); fairness grouping selector (the 9 groupings of §3.2);
  classifier variant toggle (enrolment-only / full).
- **KPI row:** n (students), dropout rate 32.12%, enrolled share
  17.95%, graduate share 49.93%, high-risk flagged count
  (reference 1,221).
- **Target panel:** target distribution (Graduate / Dropout /
  Enrolled) with the binary dropout base rate beside it and the
  censored-`Enrolled` note directly underneath.
- **Signals panel:** dropout rate by signal — 1st-sem approved =
  0 (79.4%), 2nd-sem grade = 0 (83.6%), tuition not up to date
  (86.6%), debtor (62.0%), age band, scholarship — each with its
  n and Wilson CI; the macro variables are shown only as a
  cohort-context footnote, never as per-student factors.
- **Fairness panel:** per-group observed vs predicted-positive
  rates + dropout recall, with n per level; the two gap metrics
  (demographic-parity and equal-opportunity differences) for the
  selected grouping; the full-scope numbers primary, the
  test-scope cross-check beside them; the descriptive-not-causal
  framing printed on the panel itself.
- **Classifier panel:** both models × both variants (accuracy,
  dropout-precision/recall/F1, ROC-AUC, confusion counts); the
  three-class confusion matrix for LR full; the early-warning
  framing ("semester data is measured after enrolment") directly
  beside the numbers; the enrolment-only variant labelled "what
  is knowable at enrolment".
- **Risk-band panel:** the risk-band table (low / medium / high
  with n and observed dropout rate) and the flagged-student
  table (reference 1,221 rows, filterable by band and by risk
  factor) with the risk factors per row; selecting a row shows
  the support questions that apply — the panel asks what support
  a flagged student may need, it never prescribes action.
- **Ethics and limitations panel:** the §7 ethics sheet in short
  form, always visible (not behind a collapsed section), with a
  link to the full `ETHICS_AND_LIMITATIONS.md`.
- **Footer:** the §3 attribution line; visible "synthetic
  fallback data" label if `data_source.json` says so.

### 5.2 Notebook structure (`notebooks/analysis.ipynb`)

1. Setup + `_find_root()` (Day 1 lesson) + load the 7 processed
   CSVs (never raw, never the live API).
2. Data: the single file, the 4,424 / 37 counts, the target
   distribution, the zip-format trap and the `utf-8-sig` note,
   the College Scorecard / Census rejection.
3. Outcomes: target shares, binary dropout base rate 32.12%,
   the censored-`Enrolled` handling.
4. Signals: group dropout rates with Wilson CIs, the
   1st-sem-approved and tuition signals stated plainly.
5. Inference: chi-square + Cramér's V for the 9 tests, with the
   two non-findings (international, special needs) stated plainly.
6. SQL: the 4 canonical queries run live against
   `students.sqlite`, verified against the CSV summaries.
7. Classification: both models × both variants, confusion
   matrices (binary + three-class), per-class metrics, the
   early-warning framing.
8. Fairness: the §3.2 panel — per-group rates, recall, both gap
   metrics, full scope + test-scope cross-check, with n on every
   rate.
9. Risk bands + flagged students: the 1,221 reference yield, the
   per-factor counts, the risk-factor definitions.
10. Ethics and limitations (§7, in full) + consistency checks +
    findings (carried into `outputs/insights_summary.md`).

## 6. Charts (4, all embedded in the day README Visuals section at build time)

1. `01_target_distribution.png` — target shares as a bar chart
   (Graduate 49.93% / Dropout 32.12% / Enrolled 17.95%, n=4,424)
   with the binary dropout base rate annotated and the
   censored-`Enrolled` note in the caption.
2. `02_signals.png` — dropout rate by signal, two panels: (a)
   semester signals (1st-sem approved = 0 vs > 0; 2nd-sem grade
   = 0 vs > 0); (b) socio-economic signals (tuition, debtor,
   scholarship, age band) — every bar labelled with its n and
   Wilson CI.
3. `03_fairness.png` — two panels: (a) observed vs
   predicted-positive dropout rate by gender and by age band,
   with n per level; (b) dropout-class recall by group level for
   gender, age band, and scholarship — the gap metrics annotated
   (gender parity 0.199 / opportunity 0.071; age parity 0.388 /
   opportunity 0.271).
4. `04_classifier.png` — two panels: (a) confusion matrices for
   logistic regression and decision tree (full variant), dropout
   class highlighted; (b) ROC curves for both models × both
   variants (4 curves), AUCs annotated (LR full 0.929, DT full
   0.892, LR enrolment-only 0.834, DT enrolment-only 0.776).

## 7. Insights brief (outputs/insights_summary.md) + ethics and limitations sheet (ETHICS_AND_LIMITATIONS.md)

One short brief: the 4,424 / 37 counts; target shares; the signal
rates with CIs; chi-square + Cramér's V results (including the two
non-findings); the classifier metrics (both models × both
variants); the fairness gaps (§3.2); the risk-band counts and the
flagged count (reference 1,221, 27.60%); plus **3 findings**
(e.g. semester-1 approval is the strongest early signal;
tuition status is the strongest socio-economic signal; the
enrolment-only model is much weaker, so most of the signal
arrives after enrolment) and **1 actionable recommendation**
(e.g. what a support officer should check first for a flagged
student, given what the data cannot prove). Every number
traceable to `students.csv` / `summaries.csv` / `inference.csv` /
`classifier_metrics.csv` / `fairness.csv` / `risk_bands.csv` /
`at_risk.csv`. One line notes the `Enrolled` censoring, and one
line notes the pooled marital/nationality levels and the omitted
course 33.

**The ethics and limitations sheet is a first-class deliverable,
not an appendix.** It lives at the day-folder root as
`ETHICS_AND_LIMITATIONS.md`, is linked from the README, rendered
in short form on the dashboard (always visible), and reproduced in
full as the notebook's final section. It carries, in full, the 8
items of brief §5:

1. One Portuguese higher-education institution, one dataset
   (created 2021) — nothing here generalises to other countries,
   institutions, or years.
2. `Enrolled` is a censored outcome (17.95%) — the binary
   indicator folds it in with `Graduate` as "not dropout"; the
   three-class view is shown alongside so the folding is visible.
3. Semester performance is measured after enrolment — the full
   model is an early-warning tool, not an enrolment-time forecast;
   the enrolment-only variant shows what is knowable at
   enrolment.
4. Macro variables (unemployment, inflation, GDP) have only 9–10
   distinct values — cohort-level context, not per-student
   measurements; never presented as personal risk factors, and
   excluded from both model variants.
5. Group gaps are descriptive, not causal — the gender gap (M
   45.1% vs F 25.1%), the age gap, and the scholarship/debtor
   gaps describe who drops out more often in this data; they do
   not show why, and must never be used to penalise, screen, or
   stereotype a student. The risk indicator is a prompt for
   support, not a judgement.
6. Thin groups must not carry a rate — marital-status widower
   (n=4), legally separated (n=6), facto union (n=25) are pooled
   as "other" (n=35); single non-Portuguese nationalities are
   pooled as "non-Portuguese" (n=110); course 33 (n=12) is
   omitted with its n stated (§0).
7. The data contains no names, no student identifiers, and no
   contact details — only anonymised demographic, socio-economic
   and academic attributes. A risk score must never be attached
   to an identifiable student from this project.
8. No causal identification — every finding is an association;
   the sheet states the indicator's purpose (early support) and
   its limits, and the dashboard asks what support a flagged
   student may need — it does not prescribe action against any
   student.

Plus two plan-added items: (9) the flag is the shipped
indicator's output on the full cohort (in-sample for the
re-trained model) — the test-set metrics are the generalisation
evidence; (10) the fairness gaps are descriptive disparities in
the data and the model, not proof of bias and not a reason to
act against any group.

**Where each limitation is disclosed:** README (Limitations
section, full text + link to the sheet); `ETHICS_AND_LIMITATIONS.md`
(full text, canonical); `outputs/insights_summary.md` (short form,
all 10); `notebooks/analysis.ipynb` (final section, all 10); the
dashboard (Ethics panel, short form, always visible — §5.1). No
surface may present a dropout rate, a classifier metric, a
fairness gap, or a flagged count without its limitation context
within one screen/section of it.

## 8. Success criteria checklist (from the roadmap — all must pass)

- [ ] Problem statement + audience written (README)
- [ ] Data provenance documented (data/README.md, incl. the
      direct-`data.csv` URL, the md5, the `utf-8-sig` note, the
      zip-format trap, the 4,424 / 37 counts, the pooled levels,
      and the College Scorecard / Census rejection)
- [ ] 2+ labelled charts produced (4 produced)
- [ ] 3 findings + 1 actionable recommendation
      (outputs/insights_summary.md)
- [ ] README with setup instructions, sample outputs, limitations
      + a link to ETHICS_AND_LIMITATIONS.md
- [ ] Ethics and limitations sheet delivered as a first-class
      file (ETHICS_AND_LIMITATIONS.md at the day root) and
      disclosed on every surface (README, insights summary,
      notebook, dashboard — §7)
- [ ] No credentials in the repo; no huge files committed (raw
      CSV 495,642 B, every file under 1 MB, day total under
      5 MB, per plan §3; SQLite under 1 MB)
- [ ] One metric manually validated and recorded (tester
      hand-checks one figure — e.g. the binary dropout rate
      32.12% (1,421/4,424) — from the committed CSVs, recomputed
      by hand and recorded in `test_report.md`)
- [ ] Pipeline runs end-to-end from a clean checkout (`--live`
      re-downloads and verifies the md5; `--offline` replays from
      cache, byte-identical)
- [ ] Notebook runs top-to-bottom without errors (reads processed
      CSVs + SQLite only; also executable from a copy without
      `data/raw/`)
- [ ] SQL queries run against the committed SQLite DB and match
      the CSV summaries exactly (4 canonical queries, §3.1);
      inference reported with CIs and effect sizes, never a rate
      without its n; classification limited to the two specified
      models with per-class dropout metrics, the three-class
      confusion matrix, and both variants; fairness tested across
      the §3.2 groups with both gap metrics and the n < 30 rule
      enforced per scope
- [ ] Risk-indicator rule implemented exactly as specified (§3.1:
      high band > 50% predicted probability from the primary
      model re-trained on all data → 1,221 flagged, reference);
      risk bands low < 20% / medium 20–50% / high > 50%; risk
      factors attached per flagged student; no group level
      reported with n < 30 (§0)
- [ ] Limitations disclosed on every surface (README, ethics
      sheet, insights summary, notebook, dashboard — §7)

## 9. Risks & mitigations

- The zip's `data.csv` is a different format (semicolon,
  different headers, trailing tab) → the pipeline downloads the
  direct `data.csv` only and verifies the md5 (brief §1.2); a
  test pins the header list and the md5.
- The BOM corrupts the first header under plain `utf-8` →
  the pipeline reads with `encoding="utf-8-sig"`; a test pins
  the header list.
- The marital-status codes mislead (3=widower, 4=divorced) → the
  plan fixes the mapping in §0 and a test pins the pooled counts
  (3,919 / 379 / 91 / 35).
- `Enrolled` tempts a "success" reading → the three-class
  confusion matrix is reported beside every binary metric, and
  the censored note sits under every target number (§7).
- Macro variables tempt a per-student reading → they are excluded
  from both model variants and shown only as cohort context.
- A fairness gap tempts a causal or punitive reading → the
  descriptive-not-causal framing is printed on the fairness
  panel itself and carried in full in the ethics sheet.
- The flag is in-sample for the re-trained model → the ethics
  sheet says so (item 9), and the test-set metrics are the
  generalisation evidence, shown beside the flag.
- Classifier accuracy alone would flatter the majority class
  (67.88% not-dropout) → per-class dropout metrics are the
  headline, and the enrolment-only variant prevents an
  enrolment-forecast reading.
- The non-findings (international p=0.49, special needs p=0.85)
  tempt omission → they are reported plainly in the inference
  table, the notebook, and the insights brief.
- Live fetch may be killed by a service restart (Day 20 lesson)
  → the probe already downloaded the file; complete from the
  verbatim download via `--offline` and document it.
- The validator's data-size check reads `data/` on disk → the raw
  CSV + 7 processed CSVs + SQLite are committed, so the check
  reads them directly; note any false FAIL, do not weaken the
  scanner.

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
  wait text), server killed + port verified free.
- Orchestrator `validate` **11/11** from inside the day folder.
- `tests/conftest.py` adds the day folder to `sys.path` (Day 17 fix).
- Chart images must be EMBEDDED in the README Visuals section at build
  time (not linked to an external host).
- `.gitignore` must NOT exclude `data/` — only
  `data/raw/data_synthetic.csv` is git-ignored (adapt the scaffold
  `.gitignore`, which names `*_synthetic.json`); diff it against this
  plan before sign-off (Day 1 lesson).

## 12. Brief-vs-plan differences (plan wins)

1. **Thin-cell rule fixed and checked.** The brief (§1.4) sets
   "n < 30: pool or omit" without checking it against the
   groupings. The plan checks it against every grouping in §0:
   it is safe for all 8 fairness groups and for special needs,
   pools the three thin marital levels into "other" (n=35) and
   the 20 non-Portuguese nationalities into "non-Portuguese"
   (n=110), and omits exactly one course (code 33, n=12) with
   its n stated.
2. **Course 33 corrected.** The brief (§1.4) says "course-level
   rates reportable with n shown" and "smallest 33". The
   planner's recomputation shows the smallest course is code 33
   with n=12 — below the thin-cell rule — so the plan reports
   the other 16 courses and omits code 33 with its n stated.
3. **Marital-status coding fixed.** The brief (§1.4) lists the
   marital levels without their codes. The plan fixes the codes
   (1 single, 2 married, 3 widower, 4 divorced, 5 facto union,
   6 legally separated) and the pooled "other" (widower + facto
   union + legally separated = 35). A 1/2/3 mapping would
   mislabel widowers as divorced — the planner caught this while
   recomputing.
4. **Risk bands and at-risk flag fixed.** The brief (§2.1)
   suggests the bands as a starting point and does not fix which
   model flags a student. The plan fixes low < 20% / medium
   20–50% / high > 50% on the primary model (LR full, re-trained
   on all data) and the flag as the high band, with the
   planner's recomputed reference yield: 1,221 flagged (27.60%),
   88.12% observed dropout among them.
5. **Fairness scope fixed.** The brief (§2.3) does not say whether
   fairness is computed on the test set or the full cohort. The
   plan fixes both scopes (§3.2): full scope primary (the shipped
   indicator), test scope as the held-out cross-check, with the
   n < 30 rule applied per scope — international-yes and
   special-needs-yes are omitted from test scope with their n
   stated.
6. **Special needs added to full-scope fairness.** The brief
   (§2.3) lists 8 fairness groups; special needs (n=51) meets
   the brief's own n ≥ 30 rule in full scope, so the plan adds
   it there (reported with its n and wide CI) and keeps it out
   of test scope (test n≈10).
7. **Classifier reference values added.** The brief (§2.2)
   defines the task without measured metrics. The plan adds the
   planner's recomputed reference values in §3.1 (LR full acc
   0.893, dropout-F1 0.821, AUC 0.929; DT full acc 0.860, F1
   0.765, AUC 0.892; enrolment-only variants weaker) as a sanity
   check — the coder recomputes them, never copies them.
8. **Inference reference values added.** The brief (§2.2) defines
   the tests without measured values. The plan adds the
   planner's recomputed chi-square + Cramér's V + Wilson CIs in
   §3.1 — including the two non-findings (international p=0.49,
   special needs p=0.85).
9. **Feature lists fixed; macro variables excluded.** The brief
   (§2.2) defines the variants without fixing the exact columns
   and says only not to present macro variables as personal risk
   factors. The plan fixes the 21/33-column lists and excludes
   the three macro variables from both variants entirely.
10. **SQL storage fixed.** The brief does not specify how SQL is
    demonstrated. The plan fixes it in §3.1: a committed SQLite
    DB at `data/processed/students.sqlite` (table `students`,
    4,424 rows, 41 columns) and exactly 4 canonical queries in
    `src/sql_queries.py`, run live by the notebook and verified
    against the CSV summaries by the pipeline and the tests.
11. **Frozen processed files fixed as 7 CSVs + SQLite +
    `data_source.json`.** The brief describes the outputs without
    fixing their on-disk form. The plan fixes the frozen set
    (§4): `students.csv`, `summaries.csv`, `inference.csv`,
    `classifier_metrics.csv`, `fairness.csv`, `risk_bands.csv`,
    `at_risk.csv`, `students.sqlite`, plus `data/data_source.json`.
12. **Chart set fixed to 4 named charts.** The brief requires the
    dashboard and the relationships; the plan names all four
    charts (§6) and fixes the fairness chart's gap annotations.
13. **Ethics sheet fixed as a root-level file.** The brief (§5)
    lists the sheet's content without fixing its form. The plan
    fixes it as `ETHICS_AND_LIMITATIONS.md` at the day-folder
    root (first-class deliverable), adds two items (the in-sample
    flag note and the fairness-interpretation rule), and fixes
    its disclosure on all five surfaces (§7).
14. **`data_source.json` location fixed at `data/`.** The brief (§3)
    describes the file without fixing its path; this plan puts it
    at `data/data_source.json` (the Day 1 convention in
    `AGENTS.md`), so the offline rule ("must not clobber an
    existing `data_source.json`") and the app's synthetic-label
    check both read one canonical path.
15. **No statsmodels.** The brief does not name an inference
    library. The plan fixes it: chi-square + Wilson CIs via
    scipy/numpy, no new runtime dependency beyond Day 25's
    pinned set (§5).

## 13. Token note

One verification, reused everywhere: the researcher's probe (brief
§1) is the only live data verification this day — the coder
fetches, the tester verifies the coder's run, nobody re-probes.
The planner's recomputed reference values (§3.1, §3.2, §0) are
sanity checks computed once from the researcher's probe copy of
the file, not a second probe. The optimizer and publisher reuse
the tester's verified figures verbatim (row counts, target shares,
signal rates, chi-square values, classifier metrics, fairness
gaps, flagged count); nobody recomputes a finding from scratch —
a spot-check from the committed CSVs is the most that is ever
needed. Each handoff carries its own output + the one upstream
file the next role must read (brief + plan for the coder, report
for the optimizer), not the whole history. Minimal edits: fix
clear gaps only; do not refactor working code; do not add
dependencies; do not re-run a live download when the data is
already verified in the tree.
