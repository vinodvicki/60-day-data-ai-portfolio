# Day 25 — Student Performance Analytics: Build Plan

**Status:** FROZEN — planner, 2026-12-02.
**Source:** roadmap entry (Education, Phase 2, Days 16–30) +
`research_brief.md`. No extra web searches. Describe only what the
roadmap lists: explore how attendance, past grades, and study
behaviour relate to academic outcomes; deliverable is a student
outcome dashboard and intervention questions. Core skills per the
roadmap: SQL, statistical inference, classification, dashboards.
Suggested data: UCI student datasets; College Scorecard; Census
(brief §1.1: College Scorecard and Census considered-and-rejected on
documented grounds — key required / aggregate-only — do not re-open).
No models, features, or analyses beyond the roadmap entry and the
brief's definitions (§3.1).

## 0. Mandatory threshold sanity check (Day 23 lesson — read first)

**Rule decided by this plan: NO minimum-support / minimum-cell rule
excludes any group level in this day. Every level of every grouping
is retained and reported, unconditionally.**

Day 23's ≥50-example rule collapsed a 5-class model to one class
(bug only), which cannot train — the threshold was only survivable
after being lowered to ≥25. This plan therefore checks ANY
minimum-support rule against the researcher's per-group counts
BEFORE the coder starts, as instructed. The check was done against
**every** grouping the analysis uses, from brief §1.4 and the
planner's own recomputation on the downloaded files:

| Grouping | Smallest cell | n | vs ≥50 | vs ≥25 | vs ≥20 |
|---|---|---|---|---|---|
| studytime (4 levels) | level 4 (>10 h) | 62 | pass | pass | pass |
| failures (0–3) | level 3 | 30 | FAIL | pass | pass |
| absence bands (5) | 21+ absences | 23 | FAIL | FAIL (23 < 25) | pass |
| schoolsup | yes | 119 | pass | pass | pass |
| higher | no | 89 | pass | pass | pass |
| chi-square 2×2 tables | min expected cell (pass/fail × higher) | 19.6 | n/a | n/a | — |
| ANOVA groups | smallest group (absences 21+) | 23 | — | — | — |
| at-risk rule components | failures ≥ 2 | 63 | pass | pass | pass |
| at-risk rule components | G2 < 10 & absences ≥ 10 | 59 | pass | pass | pass |

**Check result: a ≥50 rule would delete the failures=3 level and the
absences 21+ band; a ≥25 rule would still delete the absences 21+
band.** Both rules are therefore REJECTED. No threshold is imposed:
the coder must NOT apply a minimum-support rule to drop a group
level, a band, or a class, and must NOT invent a threshold of its
own. Small cells are reported with their n and a 95% CI (wide CIs
are honest, not a reason to hide a level). The chi-square tables'
smallest expected cell is 19.6 — comfortably above the usual ≥5
rule — so no table is collapsed either. The at-risk rule's two
non-fail components have n=63 and n=59, both above every threshold
above, so the rule stands as written in §3.1.

Two related guards, also frozen here (they are NOT group-exclusion
rules):

- **G3 = 0 rows are kept, flagged, never dropped** (brief §1.5):
  53 students (38 Mathematics + 15 Portuguese) scored G3 = 0. All 53
  have G1 > 0, but 20 of them also score G2 = 0 (they stopped being
  graded after the first period); only 33 sat both earlier periods and
  then scored 0 on the final. They are flagged `g3_zero` in the
  processed data and reported separately; the fail rate is published
  both ways (with: 22.03%; without: 17.86%). Dropping them would
  understate failure by 4.17 pp.
- **Merge key is the canonical 13-attribute key only** (brief
  §1.3): `school, sex, age, address, famsize, Pstatus, Medu, Fedu,
  Mjob, Fjob, reason, nursery, internet` → 382 merged rows from 366
  distinct overlapping students → 662 unique students. The
  12-attribute key over-matches at 383 rows
  and must not be used anywhere. Headline unit is the
  **subject-record (1,044)**; the unique-student count (662) is
  reported only with the merge key stated.

## 1. Problem

For secondary-school students in two Portuguese schools, how do
attendance, past grades, and study behaviour relate to final
academic outcomes — and which students should a teacher intervene
with first, on what evidence? The questions this day answers:

1. How strongly do past grades (G1, G2), attendance (absences),
   and study behaviour (studytime, past failures) relate to the
   final grade G3 — and which relationship is actually weak
   (the brief's probe says absences barely correlates)?
2. Do group means differ beyond chance — by study time, by past
   failures, by absence band — and how large are those differences
   (ANOVA + eta-squared, with 95% CIs)?
3. Can pass/fail (G3 ≥ 10) be classified from pre-final variables,
   how well, and what is knowable earlier in the year (G1-only
   variant vs G1+G2)?
4. Which students are at risk, on a fixed transparent rule, and
   what exact questions should a teacher ask for each of them?

## 2. Audience / decision-maker

A teacher, school counsellor, or education analyst looking at one
school year's outcomes and deciding where to focus limited
intervention time. This is an educational analytics prototype on
2005–2006 data from two schools — a case study, not a general claim
about students. Every chart is labelled with its n and its scope;
every association is "associated with", never "causes"; the
intervention panel asks questions, it does not prescribe actions.

## 3. Data

- Source: UCI Machine Learning Repository, dataset 320 "Student
  Performance" (Cortez & Silva, 2008), DOI 10.24432/C5TG7T,
  downloaded 2026-12-02 (brief §1). No key, no login, no rate
  limit. One static zip, 40,735 bytes, md5
  `b908a41a11800e011195dac372258c54`.
- **Nested zip — the coder unzips twice:** outer zip →
  `student.zip` (20,478 bytes, md5
  `cbb2b0deb4c00e8edda91dd43c2a793f`) → `student-mat.csv` +
  `student-por.csv` + `student.txt` + `student-merge.R`. A single
  unzip does NOT yield the CSVs.
- **Scope — FROZEN: 1,044 subject-records (395 Mathematics + 649
  Portuguese), 33 columns each, semicolon-separated, 662 unique
  students (366 distinct in both files — 382 merged rows — canonical
  13-attribute key).**
  No missing values. Pass mark G3 ≥ 10. Grade bands: Fail 0–9,
  Pass 10–13, Good 14–16, Excellent 17–20.
- **Fetch plan:** one `GET` of the static zip; verify the md5
  matches the brief's value or report the mismatch, never silently
  accept a different file; write the trimmed raw files byte-identical
  to the download. Pipeline supports `--live | --offline |
  --use-cache`. Offline run must not rewrite `data_source.json`
  when a live record exists (Days 2/6 lesson) and must reproduce
  the processed files byte-identically from the committed raws.
- **Synthetic fallback (brief §4, seed 42) ONLY to clearly-marked
  synthetic files, never overwriting real data:** trigger is the
  static zip URL returning non-200 on every attempt. Files
  `data/raw/*_synthetic.csv`, same schema; `data_source.json`
  records `synthetic: true` + `seed: 42`; README + dashboard carry
  a visible "synthetic fallback data" label. The probe returned 200
  three times, so this is a contingency only.
- **Attribution everywhere:** "Data: UCI Machine Learning
  Repository, Student Performance dataset (Cortez & Silva, 2008),
  DOI 10.24432/C5TG7T, downloaded 2026-12-02. Two secondary schools
  in Portugal (Gabriel Pereira, Mousinho da Silveira), 2005–2006
  school year."
- **Known gaps from the researcher (carried, not repaired here):**
  College Scorecard / Census rejected on documented grounds
  (brief §1.1) — do not re-open; classifier metrics not yet
  measured — the coder trains and reports them; the probe's
  correlations are the sanity reference (a classifier far below the
  G2 signal would be re-checked once).

### 3.1 Definitions (copied from brief §2 — the coder implements these exactly)

Unit of analysis: **subject-record** (1,044 rows); subject
(Mathematics / Portuguese) is always a column, never pooled
silently. Combined figures are labelled "subject-records".

**Outcome.** Final grade `G3` (0–20). **Pass** `G3 ≥ 10`;
**fail** `G3 < 10`. **Grade bands:** Fail 0–9, Pass 10–13, Good
14–16, Excellent 17–20. **G3 = 0 flag** `g3_zero` (53 rows).

**At-risk rule — FIXED by this plan (planner's recomputation on the
downloaded files, not the brief's sketch):**
`at_risk = (G3 < 10) OR (G2 < 10 AND absences ≥ 10) OR (failures ≥ 2)`.
Yield: **258 / 1,044 = 24.71%** flagged; 140/395 Mathematics
(35.4%), 118/649 Portuguese (18.2%). Components: fail 230,
G2<10 & abs≥10: 59, failures≥2: 63. **28 flagged students still
pass** (10 via the G2/absences component, 20 via failures≥2, 2 via
both) — they are the early-warning value of the rule and are shown
as "flagged but passing" in the dashboard, not hidden. The rule is
transparent and deterministic; no model score is used to flag
students.

**Relationships (descriptive + inferential).**
- **Pearson r** between each of `G1`, `G2`, `absences`,
  `studytime` and `G3`, per subject and combined, with n, 95% CI
  (Fisher z-transform) and two-sided p-value. **Never report r
  without n.** Probe reference values (combined, n=1,044): G1
  +0.809 [0.787, 0.829]; G2 +0.911 [0.900, 0.921]; absences −0.046
  [−0.106, 0.015], p=0.14 (not significant); studytime +0.162
  [0.102, 0.220]. Per-subject probe values in brief §1.4.
- **Group means with 95% CIs** for G3 by `studytime` (4 levels),
  `failures` (0–3), absence bands (0, 1–5, 6–10, 11–20, 21+),
  `schoolsup`, `higher`, `internet`, `sex`, `school`.
- **One-way ANOVA** for G3 across `studytime` levels and across
  `failures` levels, with F, p-value, eta-squared. Planner's
  reference values (combined): studytime F=10.37, p=9.9e-07,
  eta²=0.029; failures F=68.43, p=2.2e-40, eta²=0.165. (Normality:
  G3 is bounded 0–20 and skewed by the G3=0 mass; the notebook
  reports a Kruskal–Wallis cross-check alongside ANOVA and notes
  any disagreement — ANOVA is the headline, Kruskal–Wallis the
  robustness check, both reported.)
- **Chi-square test of independence** for pass/fail vs `schoolsup`
  and pass/fail vs `higher`, with Cramér's V. Reference:
  schoolsup χ²=1.01, p=0.31 (not significant — support goes to
  weaker students, selection not treatment); higher χ²=47.94,
  p=4.4e-12.
- **Multiple regression (descriptive, OLS)** of G3 on `G1, G2,
  studytime, absences, failures` — coefficients with standard
  errors and R², framed as "how much of the variation in G3 these
  variables account for together", **not** as a prediction system.
  Reference: R²=0.835; coefficients [const −0.80, G1 0.13, G2 0.96,
  studytime −0.06, absences 0.02, failures −0.26]. No train/test
  split for the OLS — it is descriptive.
- **No causal claims anywhere.**

**Classification (roadmap core skill — exactly two models).**
- **Task:** classify pass/fail (`G3 ≥ 10`) from pre-final
  variables only: `G1, G2, studytime, absences, failures` +
  binary `schoolsup`, `higher`. G3 itself is never a feature.
- **Models:** logistic regression and decision tree
  (`max_depth=3`, for interpretability). **No model beyond these
  two.** Stratified 80/20 train/test split, `random_state=42`.
  Report accuracy, precision, recall, F1 **for the fail class**
  (minority, 22.03%), and ROC-AUC. Never accuracy alone.
- **G1-only variant** (no G2) reported alongside both models, so a
  teacher can see what is knowable earlier in the year.
- **Planner's reference values** (sanity check for the coder —
  recompute, do not copy): test n=209, fail in test 46. LR G1+G2:
  acc 0.928, fail-precision 0.844, fail-recall 0.826, fail-F1
  0.835, AUC 0.972. DT G1+G2: acc 0.943, fail-precision 0.905,
  fail-recall 0.826, fail-F1 0.864, AUC 0.970. LR G1-only: acc
  0.876, fail-F1 0.735, AUC 0.929. DT G1-only: acc 0.861,
  fail-F1 0.695, AUC 0.911. If the coder's numbers differ by more
  than 0.01 on any metric, re-check the split/seed once before
  trusting them.
- **Honesty rule:** G2 is measured weeks before G3 — the
  classifier is an **early-warning** tool, not an enrolment-time
  forecast. State this beside every classifier number.

**SQL (roadmap core skill — this day DOES use SQL).**
- The combined students table is loaded into a SQLite database,
  `data/processed/students.sqlite`, table `students` (1,044 rows,
  34 columns: the 33 source columns + `subject`). The notebook
  runs four canonical SQL queries live against this database and
  the pipeline verifies the SQL results match the CSV summaries
  exactly:
  1. `SELECT subject, COUNT(*), AVG(G3), SUM(CASE WHEN G3 >= 10 THEN 1 ELSE 0 END) * 1.0 / COUNT(*) FROM students GROUP BY subject` — per-subject n, mean G3, pass rate.
  2. `SELECT studytime, COUNT(*), AVG(G3) FROM students GROUP BY studytime ORDER BY studytime` — mean G3 by study time.
  3. `SELECT failures, COUNT(*), AVG(G3) FROM students GROUP BY failures ORDER BY failures` — mean G3 by past failures.
  4. `SELECT subject, COUNT(*) FROM students WHERE G3 < 10 OR (G2 < 10 AND absences >= 10) OR failures >= 2 GROUP BY subject` — at-risk counts by subject.
- The DB is committed (small: ~1,044 rows; must stay under 1 MB).
  The app reads the CSVs; the notebook reads the DB for the SQL
  section and the CSVs elsewhere. No other storage format is used.

**Intervention questions (the roadmap deliverable).**
- Fixed question templates, generated deterministically from each
  flagged student's own row — **questions, not prescriptions**.
  Templates (each fired only when its condition holds):
  - fail (`G3 < 10`): "This student did not pass — which earlier
    signal was missed: G1, G2, or attendance?"
  - `G2 < 10`: "Second-period grade is below pass — what changed
    between the first and second period?"
  - `failures ≥ 1`: "Past class failures on record — what support
    followed the last failure?"
  - `failures ≥ 2`: "Two or more past failures — is a repeat year
    or a structured catch-up plan under discussion?"
  - `absences ≥ 10`: "10+ absences — is the cause known (health,
    transport, family) and documented?"
  - `studytime = 1`: "Study time under 2 hours a week — what is
    taking the student's time after school?"
  - `schoolsup = no` and flagged: "No extra educational support in
    place — has it been offered?"
  - `g3_zero`: "Final grade is 0 although the first-period grade is
    above 0 — did the student sit the final assessment?"
  - `higher = no`: "Student does not aim for higher education —
    has anyone asked what they plan to do next?"
  - every flagged student: "Who owns the follow-up, and by when?"
- The dashboard shows the at-risk table (258 rows, filterable by
  subject and by risk factor) and, for a selected student, the
  questions above that apply to that row. The notebook lists the
  templates and counts how many flagged students trigger each one.

## 4. File tree (exact)

```
day-25-student-performance-analytics/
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
│   │   ├── student-mat.csv  (395 rows, as downloaded)
│   │   ├── student-por.csv  (649 rows, as downloaded)
│   │   ├── student.txt
│   │   └── student-merge.R
│   │   └── (only if UCI unreachable: *_synthetic.csv,
│   │        git-ignored, seed 42, clearly labelled)
│   └── processed/
│       ├── students.csv
│       ├── summaries.csv
│       ├── correlations.csv
│       ├── inference.csv
│       ├── classifier_metrics.csv
│       ├── at_risk.csv
│       └── students.sqlite
├── notebooks/analysis.ipynb
├── src/
│   ├── __init__.py
│   ├── data_pipeline.py
│   ├── stats.py
│   ├── classify.py
│   ├── sql_queries.py
│   ├── make_charts.py
│   └── app.py
├── outputs/
│   ├── insights_summary.md
│   └── charts/
│       ├── 01_grade_distribution.png
│       ├── 02_relationships.png
│       ├── 03_group_means.png
│       └── 04_classifier.png
├── screenshots/dashboard.png
└── tests/
    ├── conftest.py
    ├── test_pipeline.py
    ├── test_stats.py
    ├── test_classify.py
    ├── test_sql.py
    ├── test_make_charts.py
    └── test_smoke.py
```

**FROZEN processed-file list:** the 6 CSVs above plus
`students.sqlite` plus `data/data_source.json` are the complete
processed set. No file is added after the first pipeline run — if
a chart or the app needs a number, it reads one of these files.
The pipeline writes exactly these files and nothing else.

- `data/processed/students.csv` — 1,044 rows, one per
  subject-record. Columns: the 33 source columns + `subject`
  (Mathematics/Portuguese) + `pass` (bool) + `grade_band` +
  `g3_zero` (bool) + `at_risk` (bool) + `abs_band`
  (0 / 1–5 / 6–10 / 11–20 / 21+).
- `data/processed/summaries.csv` — one row per group level:
  columns `grouping, level, n, mean_g3, ci_low, ci_high,
  pass_rate, subject` (`subject` = Mathematics / Portuguese /
  Combined). Groupings: studytime, failures, abs_band, schoolsup,
  higher, internet, sex, school.
- `data/processed/correlations.csv` — one row per (variable,
  scope): columns `variable, subject, n, r, ci_low, ci_high,
  p_value`. Variables: G1, G2, absences, studytime. Scopes:
  Mathematics, Portuguese, Combined.
- `data/processed/inference.csv` — one row per test: columns
  `test, grouping, statistic, p_value, effect_size,
  effect_label, note`. Tests: ANOVA studytime, ANOVA failures,
  Kruskal–Wallis studytime, Kruskal–Wallis failures, chi-square
  schoolsup, chi-square higher, OLS (one row per coefficient +
  one R² row).
- `data/processed/classifier_metrics.csv` — one row per
  (model, variant): columns `model, variant, n_test, n_fail_test,
  accuracy, precision_fail, recall_fail, f1_fail, roc_auc,
  tn, fp, fn, tp`. Models: logistic_regression,
  decision_tree (max_depth=3). Variants: G1+G2, G1-only.
- `data/processed/at_risk.csv` — 258 rows (the flagged
  subject-records): columns `subject, school, sex, age, G1, G2,
  G3, absences, studytime, failures, schoolsup, higher, g3_zero,
  risk_factors` (semicolon-joined factor names),
  `questions` (semicolon-joined question texts from §3.1).
- `data/processed/students.sqlite` — table `students`, 1,044
  rows, 34 columns (33 source + `subject`).
- `data/data_source.json` — download date, URL, outer/inner zip
  md5s, row counts, overlap (366 distinct / 382 merged rows / 662 unique,
  canonical key),
  `synthetic: false` (or `synthetic: true` + `seed: 42` when the
  synthetic fallback is used).

**No serialized model file** is committed: both classifiers are
re-trained in-memory from the CSVs at `random_state=42`, so the
metrics are always reproducible from the committed data.

## 5. Per-file responsibilities

- `src/data_pipeline.py` — live fetch (one `GET` of the static
  zip; verify outer md5 `b908a41a…` or report the mismatch;
  unzip twice; write the 4 raw files byte-identical); build the
  combined `students.csv` (1,044 rows, derived columns per §4);
  build the SQLite DB + run the 4 canonical SQL queries and
  verify them against the CSV summaries; write the 6 frozen
  processed CSVs + `data_source.json`; synthetic fallback writes
  `data/raw/*_synthetic.csv` only, never overwriting real raws.
  CLI: `--live | --offline | --use-cache`. No network in
  `--offline`. Offline run must not rewrite `data_source.json`
  when a live record exists and must reproduce the processed
  files byte-identically from the committed raws.
  `def download_zip(url: str, dest: Path) -> Path`
  `def extract_nested(zip_path: Path, out_dir: Path) -> list[Path]`
  `def load_raw(raw_dir: Path) -> pd.DataFrame`
  `def build_processed(raw_dir: Path, processed_dir: Path) -> None`
  `def build_sqlite(students: pd.DataFrame, db_path: Path) -> None`
  `def main() -> None` (argparse for the three modes).
- `src/stats.py` — pure functions; no I/O except through explicit
  arguments:
  `def pearson_ci(x: pd.Series, y: pd.Series) -> dict`
  (r, 95% CI via Fisher z, two-sided p, n);
  `def group_means(df: pd.DataFrame, grouping: str) -> pd.DataFrame`
  (n, mean, 95% CI, pass rate per level);
  `def anova(df: pd.DataFrame, grouping: str) -> dict`
  (F, p, eta-squared);
  `def kruskal(df: pd.DataFrame, grouping: str) -> dict`
  (H, p, eta-squared approximation);
  `def chi_square(df: pd.DataFrame, col: str) -> dict`
  (χ², p, Cramér's V, min expected cell);
  `def ols(df: pd.DataFrame, features: list[str]) -> dict`
  (coefficients, standard errors, t, p, R² — numpy lstsq, no new
  dependency);
  `def grade_band(g3: float) -> str`
  `def absence_band(absences: int) -> str`
  `def at_risk_flags(row: pd.Series) -> list[str]`
  (the §3.1 rule's triggered components);
  `def intervention_questions(row: pd.Series) -> list[str]`
  (the §3.1 templates that apply to the row).
  Every function returns a value on valid input and raises only on
  a genuinely empty frame; a single bad row never aborts a
  summary (it is counted and reported).
- `src/classify.py` — pure functions; no I/O except through
  explicit arguments:
  `def make_features(df: pd.DataFrame, variant: str) -> tuple[pd.DataFrame, pd.Series]`
  (variant `G1+G2` or `G1-only`; target is fail = G3 < 10);
  `def train_evaluate(X_train, y_train, X_test, y_test, model: str) -> dict`
  (logistic_regression / decision_tree max_depth=3; accuracy,
  precision/recall/F1 for the fail class, ROC-AUC, confusion
  counts tn/fp/fn/tp);
  `def split_data(X, y) -> tuple[...]` (stratified 80/20,
  `random_state=42`).
  No model file is written; training is in-memory only.
- `src/sql_queries.py` — the 4 canonical SQL queries from §3.1 as
  string constants (`SQL_PASS_BY_SUBJECT`,
  `SQL_MEAN_BY_STUDYTIME`, `SQL_MEAN_BY_FAILURES`,
  `SQL_AT_RISK_BY_SUBJECT`) + `def run_queries(db_path: Path) ->
  dict[str, pd.DataFrame]`. No other SQL is written anywhere —
  the notebook and the tests import these constants.
- `src/make_charts.py` — draws the 4 charts from processed CSVs
  only, to scale, legible, 1280 px wide. Absences are shown
  banded (never a linear axis to 75). `def main() -> None`.
- `src/app.py` — Streamlit student outcome dashboard: reads
  processed CSVs only — never the live API, never the raw zip.
  Layout (§5.1): subject toggle, KPI row, grade distribution,
  relationships panel, group-means panel, classifier panel,
  at-risk table + question panel, limitations panel, footer
  attribution; visible "synthetic fallback data" label if
  `data_source.json` says so.
- `notebooks/analysis.ipynb` — reads processed CSVs + the SQLite
  DB (SQL section only); reproduces the headline numbers and the
  4 charts inline; runs the §3.1 consistency checks (pass rates
  sum from the CSVs; SQL results match the CSV summaries exactly;
  at-risk count 258; correlations within the probe's CIs);
  `_find_root()` from the notebook file location (Day 1 lesson);
  also executable from a copy without `data/raw/` (it never
  touches raw).
- `tests/conftest.py` — sys.path bootstrap (Day 17 fix: adds the
  day folder to `sys.path` so `src.*` imports resolve) + a small
  seeded synthetic fixture (test-only, clearly labelled; never
  written to `data/`).
- `tests/test_pipeline.py` — raw-file shape (2 CSVs, 395 + 649
  rows, 33 columns, `;` separator, 0 nulls), derived columns
  (pass/grade_band/g3_zero/at_risk/abs_band), the canonical merge
  (366 distinct overlap / 382 merged rows, 662 unique — and the
  12-attribute key's 383 is rejected by a dedicated test), offline
  reproducibility
  (byte-identical processed files from committed raws),
  `data_source.json` not clobbered by an offline run, at-risk
  count 258, G3=0 count 53.
- `tests/test_stats.py` — Pearson r vs hand-computed values
  (combined G2–G3 ≈ 0.911, absences–G3 ≈ −0.046 with p > 0.05),
  CI construction (Fisher z, width shrinks with n), ANOVA
  (studytime F ≈ 10.4, failures F ≈ 68.4, eta² 0.029 / 0.165),
  chi-square (schoolsup p ≈ 0.31, higher p < 1e-10, Cramér's V),
  OLS (R² ≈ 0.835, G2 coefficient ≈ 0.96), grade/abs band
  boundaries, at-risk rule components (each fires independently),
  question templates (each fires only on its condition).
- `tests/test_classify.py` — split is stratified 80/20 with 46
  fail in test (n=209), both models train, metrics in [0, 1],
  fail-recall reported (not accuracy alone), G1-only variant
  weaker than G1+G2 on AUC (sanity: earlier signal is weaker),
  no G3 leakage (feature list excludes G3), deterministic
  re-train (same metrics on repeat).
- `tests/test_sql.py` — DB exists, table `students` has 1,044
  rows and 34 columns, each canonical query returns the expected
  shape, SQL pass rates match `students.csv` exactly, SQL
  at-risk counts match `at_risk.csv` (140 Mathematics, 118
  Portuguese).
- `tests/test_make_charts.py` — charts render from the processed
  CSVs (files exist, non-empty, PNG headers valid).
- `tests/test_smoke.py` — README embeds the 4 charts + dashboard
  preview, all referenced files exist, no secrets in tree.
- `requirements.txt` — pinned at optimizer time to the
  venv-verified versions (pandas, numpy, matplotlib,
  scikit-learn, scipy, streamlit, requests, pytest, pytest-cov,
  jupyter, nbformat). **No new runtime dependency** — OLS uses
  numpy lstsq, inference uses scipy; statsmodels is NOT added.
  `src/requirements.txt` already forwards to it for Streamlit
  Cloud; do not list versions twice.

### 5.1 Streamlit dashboard layout (student outcome dashboard)

- **Header:** title, scope statement ("1,044 subject-records from
  662 students in two Portuguese secondary schools, 2005–2006 —
  a case study, not a general claim about students"), download
  date.
- **Controls (sidebar):** subject toggle — Mathematics /
  Portuguese / Combined (default Combined); at-risk filter
  (all / flagged only); grade-band filter.
- **KPI row (for the selected subject):** n (subject-records),
  mean G3, pass rate, fail count, at-risk count.
- **Grade panel:** G3 distribution histogram by subject with the
  pass line at 10 marked; grade-band shares; the G3=0 count shown
  separately with its explanation.
- **Relationships panel:** G3 vs G2 scatter (colour by subject,
  pass line at 10 on both axes) + the correlation table (r, 95%
  CI, n, p for G1, G2, absences, studytime) with the
  absences finding stated plainly ("no linear relationship",
  r ≈ −0.05, p = 0.14).
- **Group-means panel:** mean G3 by studytime, by failures, by
  absence band — with 95% CI error bars and n per level; the
  schoolsup selection note beside its number.
- **Classifier panel:** both models × both variants (accuracy,
  fail-precision/recall/F1, ROC-AUC, confusion counts); the
  early-warning framing ("G2 is measured weeks before the final")
  directly beside the numbers; the G1-only variant labelled
  "what is knowable earlier in the year".
- **At-risk panel:** the at-risk table (258 rows, filterable by
  subject and risk factor) with the risk factors per row; select
  a row to see the intervention questions that apply to that
  student; the "flagged but passing" count (28) shown.
- **Limitations panel:** the §7 limitations in short form, always
  visible (not behind a collapsed section).
- **Footer:** the §3 attribution line; visible "synthetic fallback
  data" label if `data_source.json` says so.

### 5.2 Notebook structure (`notebooks/analysis.ipynb`)

1. Setup + `_find_root()` (Day 1 lesson) + load the 6 processed
   CSVs (never raw, never the live API).
2. Data: the two files, the 1,044 / 662 counts, the canonical
   13-attribute merge, the G3=0 flag (53 rows).
3. Outcomes: grade distribution, pass rates by subject (67.09% /
   84.59% / 77.97%), grade bands, fail rate both ways (22.03% /
   17.86%).
4. Relationships: correlations with CIs, group means with CIs,
   the absences non-finding stated plainly.
5. Inference: ANOVA + Kruskal–Wallis, chi-square, OLS — with the
   no-causality framing.
6. SQL: the 4 canonical queries run live against
   `students.sqlite`, verified against the CSV summaries.
7. Classification: both models × both variants, confusion
   matrices, per-class metrics, the early-warning framing.
8. At-risk + intervention questions: the 258 flagged rows, the
   per-template trigger counts, the question templates.
9. Consistency checks + limitations (§7) + findings (carried into
   `outputs/insights_summary.md`).

## 6. Charts (4, all embedded in the day README Visuals section at build time)

1. `01_grade_distribution.png` — G3 histograms (Mathematics /
   Portuguese, two panels), pass line at 10 marked, pass rates
   annotated (67.09% / 84.59%), G3=0 bar labelled separately.
2. `02_relationships.png` — two panels: (a) G3 vs G2 scatter
   (colour by subject, pass lines at 10); (b) G3 vs absences
   scatter with the absence-band means overlaid (banded, never a
   linear axis to 75) — caption states the linear correlation is
   ≈ 0.
3. `03_group_means.png` — mean G3 with 95% CI error bars, three
   panels: by studytime, by past failures, by absence band; n per
   level annotated; caption notes the flattening above 5–10 h
   study and the failures gradient.
4. `04_classifier.png` — two panels: (a) confusion matrices for
   logistic regression and decision tree (G1+G2 variant), fail
   class highlighted; (b) ROC curves for both models × both
   variants (4 curves), AUCs annotated.

## 7. Insights brief (outputs/insights_summary.md + README findings)

One short brief: the 1,044 / 662 counts; pass rates by subject;
the four correlations with CIs; the group means (studytime,
failures, absence bands); ANOVA + chi-square + OLS results; the
classifier metrics (both models × both variants); the at-risk
count (258, 24.71%) and the per-template trigger counts; plus
**3 findings** (e.g. past grades dominate; attendance has no
linear relationship; past failures are the strongest behavioural
signal) and **1 actionable recommendation** (e.g. what a teacher
should check first for a flagged student, given what the data
cannot prove). Every number traceable to `students.csv` /
`summaries.csv` / `correlations.csv` / `inference.csv` /
`classifier_metrics.csv` / `at_risk.csv`. One line notes the G3=0
handling, and one line notes the 366/382/662 merge with its key.

**Limitations (§5 of the brief — carried verbatim in substance,
and disclosed on every surface):** (1) two schools, one city,
2005–2006 — a case study, not a general claim; (2) G3=0 for 53
students — fail rate 22.03% with them, 17.86% without; (3)
absences barely correlate linearly — no smooth-gradient claim;
(4) study time is self-reported in 4 coarse bands; (5)
`schoolsup` goes to weaker students — selection, not treatment;
(6) G2 is weeks before G3 — classifier is early-warning, not an
enrolment forecast; (7) 366 distinct students in both subjects (382
merged rows) — combined figures are subject-records, not independent
students; (8) grades
are on the Portuguese 0–20 scale, pass at 10; (9) no causal
identification — associations only, questions not prescriptions.

**Where each limitation is disclosed:** README (Limitations
section, full text); `outputs/insights_summary.md` (short form,
all 9); `notebooks/analysis.ipynb` (section 9, all 9); the
dashboard (Limitations panel, short form, always visible —
§5.1). No surface may present a pass rate, a correlation, a
classifier metric, or an at-risk count without its limitation
context within one screen/section of it.

## 8. Success criteria checklist (from the roadmap — all must pass)

- [ ] Problem statement + audience written (README)
- [ ] Data provenance documented (data/README.md, incl. the
      nested-zip note, the md5s, the 1,044 / 662 counts, the
      canonical merge key, and the College Scorecard / Census
      rejection)
- [ ] 2+ labelled charts produced (4 produced)
- [ ] 3 findings + 1 actionable recommendation
      (outputs/insights_summary.md)
- [ ] README with setup instructions, sample outputs, limitations
- [ ] No credentials in the repo; no huge files committed (raw
      CSVs + txt + R file under 1 MB each, day total under 5 MB,
      per plan §3; SQLite under 1 MB)
- [ ] One metric manually validated and recorded (tester
      hand-checks one figure — e.g. the combined pass rate
      77.97% — from the committed CSVs, recomputed by hand and
      recorded in `test_report.md`)
- [ ] Pipeline runs end-to-end from a clean checkout (`--live`
      re-downloads and verifies the md5; `--offline` replays from
      cache, byte-identical)
- [ ] Notebook runs top-to-bottom without errors (reads processed
      CSVs + SQLite only; also executable from a copy without
      `data/raw/`)
- [ ] SQL queries run against the committed SQLite DB and match
      the CSV summaries exactly (4 canonical queries, §3.1);
      inference reported with CIs and effect sizes, never r alone;
      classification limited to the two specified models with
      per-class fail metrics and the G1-only variant; intervention
      panel asks questions, never prescribes actions
- [ ] At-risk rule implemented exactly as specified (§3.1:
      fail OR (G2<10 AND absences≥10) OR failures≥2 → 258 flagged,
      28 flagged-but-passing); G3=0 rows kept and flagged (53);
      no group level dropped by any threshold (§0)
- [ ] Limitations disclosed on every surface (README,
      insights summary, notebook, dashboard — §7)

## 9. Risks & mitigations

- The nested zip (outer → inner) traps a single unzip → the
  pipeline unzips twice and verifies both md5s (brief §1); a
  test asserts the raw files exist after extraction.
- The 12-attribute merge key over-matches (383 vs 382 merged rows) → the
  plan fixes the canonical 13-attribute key (§0) and a test
  pins 366/382/662 and rejects 383/661.
- The absences non-finding tempts a "more absences = lower
  grades" claim → the dashboard and README state the linear
  correlation (≈ −0.05, p = 0.14) plainly, and chart 02 is
  banded, never a linear axis to 75.
- `schoolsup`'s negative association tempts a treatment reading
  → the selection note appears wherever the number appears (§7).
- The G3=0 mass (53 rows) skews means and the ANOVA normality
  assumption → G3=0 rows are flagged and reported both ways; a
  Kruskal–Wallis cross-check runs alongside ANOVA.
- Classifier accuracy alone would flatter the majority class
  (77.97% pass) → per-class fail metrics are the headline, and
  the G1-only variant prevents an enrolment-forecast reading.
- Live fetch may be killed by a service restart (Day 20 lesson)
  → the probe already downloaded the zip; complete from the
  verbatim download via `--offline` and document it.
- The validator's data-size check reads `data/` on disk → the 4
  raw files + 6 processed CSVs + SQLite are committed, so the
  check reads them directly; note any false FAIL, do not weaken
  the scanner.

## 10. Build order

researcher (done) → planner (this file) → coder (venv, pipeline,
stats, classification, SQL, charts, app, notebook, tests, gates) →
tester (independent re-verification + smoke + hand-validation) →
optimizer (gaps only, re-run gates) → publisher (stage PNGs first,
then text push — STAGING ONLY in this run, no GitHub writes).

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
  `data/raw/*_synthetic.csv` is git-ignored (adapt the scaffold
  `.gitignore`, which names `*_synthetic.json`); diff it against this
  plan before sign-off (Day 1 lesson).

## 12. Brief-vs-plan differences (plan wins)

1. **Threshold rule decided: none.** The brief (§1.4) says "no
   subgroup is thin" without setting a rule. The plan sets it
   explicitly in §0: no minimum-support rule excludes any group
   level; a ≥50 rule would delete failures=3 and absences 21+,
   and a ≥25 rule would still delete absences 21+ — both are
   rejected, with the per-cell counts recorded in §0.
2. **At-risk rule fixed.** The brief (§2.1) sketches the rule
   without its yield. The plan fixes it in §3.1 with the
   planner's recomputed yield: 258 / 1,044 = 24.71% flagged (140
   Mathematics, 118 Portuguese), 28 flagged-but-passing.
3. **Classifier reference values added.** The brief (§2.3) defines
   the task without measured metrics. The plan adds the planner's
   recomputed reference values in §3.1 (LR G1+G2 acc 0.928,
   fail-F1 0.835, AUC 0.972; DT acc 0.943, fail-F1 0.864, AUC
   0.970; G1-only variants weaker) as a sanity check — the coder
   recomputes them, never copies them.
4. **Inference reference values added.** The brief (§2.2) defines
   the tests without measured values. The plan adds the planner's
   recomputed ANOVA (studytime F=10.37, eta²=0.029; failures
   F=68.43, eta²=0.165), chi-square (schoolsup p=0.31, higher
   p=4.4e-12), OLS (R²=0.835), and combined correlations with
   95% CIs as sanity references — the coder recomputes them.
5. **SQL storage fixed.** The brief does not specify how SQL is
   demonstrated. The plan fixes it in §3.1: a committed SQLite
   DB at `data/processed/students.sqlite` (table `students`,
   1,044 rows, 34 columns) and exactly 4 canonical queries in
   `src/sql_queries.py`, run live by the notebook and verified
   against the CSV summaries by the pipeline and the tests.
6. **Frozen processed files fixed as 6 CSVs + SQLite +
   `data_source.json`.** The brief describes the outputs without
   fixing their on-disk form. The plan fixes the frozen set (§4):
   `students.csv`, `summaries.csv`, `correlations.csv`,
   `inference.csv`, `classifier_metrics.csv`, `at_risk.csv`,
   `students.sqlite`, plus `data/data_source.json`.
7. **Chart set fixed to 4 named charts.** The brief requires the
   dashboard and the relationships; the plan names all four
   charts (§6), requires the pass line at 10 on charts 01–02,
   banded (never linear-to-75) absences on charts 02–03, and
   confusion matrices + ROC curves on chart 04.
8. **`data_source.json` location fixed at `data/`.** The brief (§3)
   describes the file without fixing its path; this plan puts it
   at `data/data_source.json` (the Day 1 convention in
   `AGENTS.md`), so the offline rule ("must not clobber an
   existing `data_source.json`") and the app's synthetic-label
   check both read one canonical path.
9. **No statsmodels.** The brief does not name an OLS library.
   The plan fixes it: OLS via numpy lstsq with manual standard
   errors, inference via scipy — no new runtime dependency
   beyond Day 24's pinned set (§5).

## 13. Token note

One verification, reused everywhere: the researcher's probe (3
requests + the downloaded zip, brief §1) is the only live data
verification this day — the coder fetches, the tester verifies the
coder's run, nobody re-probes. The planner's recomputed reference
values (§3.1, §0) are sanity checks, not a second probe. The
optimizer and publisher reuse the tester's verified figures
verbatim (row counts, pass rates, correlations, ANOVA/chi-square/
OLS values, classifier metrics, at-risk count); nobody recomputes
a finding from scratch — a spot-check from the committed CSVs is
the most that is ever needed. Each handoff carries its own output
+ the one upstream file the next role must read (brief + plan for
the coder, report for the optimizer), not the whole history.
Minimal edits: fix clear gaps only; do not refactor working code;
do not add dependencies; do not re-run a live download when the
data is already verified in the tree.
