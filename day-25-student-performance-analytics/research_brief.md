# Day 25 — Student Performance Analytics: Research Brief

**Status:** VERIFIED — researcher probe complete 2026-12-02 (Wednesday).
**Sector:** Education, Phase 2 (Days 16–30).
**Roadmap entry (verbatim, build only this):** "DAY 25 | Student Performance Analytics. Problem / analysis: Explore how attendance, past grades, and study behavior relate to academic outcomes. GitHub deliverable: Student outcome dashboard and intervention questions." Section core skills: SQL, statistical inference, classification, dashboards. Suggested data: UCI student datasets; College Scorecard; Census.
**Business question:** For secondary-school students, how do attendance, past grades, and study behaviour relate to final academic outcomes — and which students should a teacher intervene with first, on what evidence?

## 1. Data source — verified by probe

- **Source:** UCI Machine Learning Repository, dataset 320 "Student Performance" (P. Cortez & A. Silva, 2008). DOI: 10.24432/C5TG7T.
- **Download URL (verified HTTP 200, 2026-12-02):** `https://archive.ics.uci.edu/static/public/320/student+performance.zip` — outer zip 40,735 bytes, md5 `b908a41a11800e011195dac372258c54`. **Nested zip:** the outer zip contains only `student.zip` (20,478 bytes, md5 `cbb2b0deb4c00e8edda91dd43c2a793f`), which contains `student-mat.csv`, `student-por.csv`, `student.txt`, `student-merge.R`. The coder must unzip twice — a single unzip does NOT yield the CSVs (probe hit this exact trap).
- **Landing page (verified HTTP 200):** `https://archive.ics.uci.edu/dataset/320/student+performance`.
- **API metadata (verified HTTP 200):** `https://archive.ics.uci.edu/api/dataset?id=320` — returns JSON with `uci_id: 320`, `num_instances: 649`, `num_features: 30`, `has_missing_values: "no"`, `year_of_dataset_creation: 2008`, `last_updated: "Fri Jan 05 2024"`. **Caution:** the API's `num_instances: 649` counts only the Portuguese file; the API `data_url` (`.../static/public/320/data.csv`) is a single file, not both. The coder downloads the **static zip**, not the API `data.csv`.
- **Licence / terms:** UCI ML Repository data is provided for research/educational use; cite Cortez & Silva (2008) and the DOI. No key, no login, no rate limit observed (3 probe requests, all 200, ~2 s each).
- **Attribution line (README + `data/README.md` + dashboard footer):** "Data: UCI Machine Learning Repository, Student Performance dataset (Cortez & Silva, 2008), DOI 10.24432/C5TG7T, downloaded 2026-12-02. Two secondary schools in Portugal (Gabriel Pereira, Mousinho da Silveira), 2005–2006 school year."
- **Probe artefacts:** probe script + log at `~/workspace/day25_probe/` (`day25_probe_log.jsonl`, `day25_probe_summary.json`, `student.txt` copy). No example solutions were fetched and nothing was copied; endpoints and data only.

### 1.1 Why UCI, not the other two suggested sources

- **College Scorecard** (U.S. Department of Education, `https://api.data.gov/ed/collegescorecard/v1/schools`): the API requires a free API key (`api_key` parameter) and returns institution-level aggregates (graduation rates, earnings), not student-level attendance/grades/study behaviour. No student-level outcome analysis is possible from it. **Not used** — recorded here so the choice is auditable.
- **U.S. Census** (e.g. American Community Survey via `https://api.census.gov`): no key needed for small queries, but it is geography-level aggregate data (tract/county), with no student attendance, grades, or study behaviour. **Not used** — same reason.
- **UCI is the only suggested source that contains the three roadmap variables** (attendance, past grades, study behaviour) at student level. The plan therefore builds on UCI alone and says so in the README; the other two are listed as considered-and-rejected, not silently dropped.

### 1.2 What the files contain (verified from the downloaded zip, not from memory)

| File | Rows | Columns | Separator |
|---|---|---|---|
| `student-mat.csv` (Mathematics) | 395 | 33 | `;` |
| `student-por.csv` (Portuguese language) | 649 | 33 | `;` |
| **Total subject-records** | **1,044** | 33 | — |

- **Columns identical in both files** (verified: same 33 names, same order): `school, sex, age, address, famsize, Pstatus, Medu, Fedu, Mjob, Fjob, reason, guardian, traveltime, studytime, failures, schoolsup, famsup, paid, activities, nursery, higher, internet, romantic, famrel, freetime, goout, Dalc, Walc, health, absences, G1, G2, G3`. Full definitions in `student.txt` (copied to the probe folder; the coder reproduces the codebook in `data/README.md`).
- **No missing values** in either file (verified: 0 nulls in both).
- **Grades:** G1 (first period), G2 (second period), G3 (final) — numeric 0–20. **Pass mark is G3 ≥ 10** (Portuguese 0–20 scale; 10 is the pass threshold — the dataset's own convention, used by Cortez & Silva).
- **Key variables for the roadmap question:** `absences` (0–93, count of school absences), `G1`, `G2` (past grades), `studytime` (1 = <2 h/week, 2 = 2–5 h, 3 = 5–10 h, 4 = >10 h), `failures` (past class failures, 0–3), `G3` (final grade, outcome).

### 1.3 Totals — recomputed from the downloaded files (Day 24 lesson: never trust a printed total)

| Quantity | Recomputed value | How |
|---|---|---|
| Mathematics rows | 395 | `len(student-mat.csv)` |
| Portuguese rows | 649 | `len(student-por.csv)` |
| **Total subject-records** | **1,044** | 395 + 649 = 1,044 |
| Students in both files (distinct) | 366 | canonical 13-attribute merge from `student-merge.R` (`school, sex, age, address, famsize, Pstatus, Medu, Fedu, Mjob, Fjob, reason, nursery, internet`) — **reproduced exactly: 382 merged rows from 366 distinct students** |
| **Unique students** | **662** | 395 + 649 − 382 = 662 (391 + 637 − 366 = 662 checks too) |
| Mathematics pass (G3 ≥ 10) | 265 / 395 = **67.09%** | counted |
| Portuguese pass (G3 ≥ 10) | 549 / 649 = **84.59%** | counted |
| **Combined pass** | **814 / 1,044 = 77.97%** | (265 + 549) / 1,044 |
| **Combined fail (G3 < 10)** | **230 / 1,044 = 22.03%** | counted |
| Mathematics mean G3 | 10.42 | computed |
| Portuguese mean G3 | 11.91 | computed |
| **Combined mean G3** | **11.34** | (ΣG3 mat + ΣG3 por) / 1,044 |

**Trap caught by recomputation (recorded for the planner):** a 12-attribute merge key (the 13 canonical attributes minus `nursery`/`internet`, plus `guardian`) matches **383** pairs, not 382 — one false pair shares those 12 attributes. The canonical 13-attribute key from `student-merge.R` reproduces the documented 382 exactly. The coder must use the **13-attribute canonical key** for any de-duplication; the planner must not use 383 or 661 anywhere. Headline unit is the **subject-record (1,044)**; the unique-student count (662) is reported only with the merge key stated.

### 1.4 Probe-measured relationships (the gate — what the data can actually answer)

Pearson correlations with final grade G3, computed from the downloaded files:

| Relationship | Mathematics (n=395) | Portuguese (n=649) | Reading |
|---|---|---|---|
| G1 (1st period) vs G3 | +0.80 | +0.83 | Strong — past grades predict the final grade |
| G2 (2nd period) vs G3 | +0.90 | +0.92 | Very strong — G2 is the single best predictor |
| absences vs G3 | +0.03 | −0.09 | **Essentially zero linear relationship** — attendance as a raw count does not track G3 linearly |
| studytime vs G3 | +0.10 | +0.25 | Weak-to-moderate, stronger in Portuguese |

Group means, combined file (n=1,044), G3:

| Grouping | Mean G3 by level |
|---|---|
| studytime | 1 (<2 h): 10.58 (n=317) · 2 (2–5 h): 11.34 (n=503) · 3 (5–10 h): 12.49 (n=162) · 4 (>10 h): 12.27 (n=62) |
| failures (past) | 0: 12.06 (n=861) · 1: 8.43 (n=120) · 2: 7.49 (n=33) · 3: 6.80 (n=30) |
| absences band | 0: 10.89 (n=359) · 1–5: 11.91 (n=368) · 6–10: 11.67 (n=202) · 11–20: 10.35 (n=92) · 21+: 10.44 (n=23) |
| schoolsup (extra support) | no: 11.45 (n=925) · yes: 10.49 (n=119) — support goes to weaker students, not a treatment effect |
| higher (wants higher ed) | no: 8.35 (n=89) · yes: 11.62 (n=955) |
| internet at home | no: 10.54 (n=217) · yes: 11.55 (n=827) |
| sex | F: 11.45 (n=591) · M: 11.20 (n=453) |
| school | GP: 11.63 (n=772) · MS: 10.52 (n=272) |

**Reading the gate:** the roadmap's three relationships are all answerable, but **not all in the same direction or strength** — past grades dominate (G2 r ≈ 0.90), past failures are the strongest behavioural signal (0 failures → 12.06 vs 3 failures → 6.80), study time helps up to 5–10 h then flattens, and **raw absence counts barely correlate with G3** (r ≈ 0.03 / −0.09) — the honest finding is that attendance matters at the extreme (11+ absences: mean ≈ 10.4 vs 11.9 at 1–5 absences), not as a smooth gradient. The dashboard must show this, not claim "more absences = lower grades" as a linear rule. **No subgroup is thin:** the smallest analysis cell in the plan (studytime 4, n=62; absences 21+, n=23) is still above the Day 23 danger thresholds — see plan §0.

### 1.5 G3 = 0 — a data fact, not an error

- Mathematics: **38 students (9.6%) score G3 = 0**; Portuguese: **15 (2.3%)**. All 53 have G1 > 0 (verified: 0 of the 53 have G1 = 0) — they all sat the first period. But **20 of the 53 also score G2 = 0** (13 Mathematics, 7 Portuguese), so they stopped being graded after the first period; only **33 have both G1 > 0 and G2 > 0**. The dataset documentation does not explain why; the standard reading (Cortez & Silva) is that these students did not sit / failed the final assessment, with the G2 = 0 subgroup having dropped out of grading earlier. **Rule:** G3 = 0 rows are kept, flagged as `g3_zero` in the processed data, and reported separately — never silently dropped, never treated as "scored zero on a test they took". The fail rate with and without them is reported both ways (with: 22.03%; without: (230−53)/(1,044−53) = 177/991 = 17.86%).

### 1.6 Absences distribution — heavy tail, one extreme

- Mathematics absences: mean 5.71, median 4, max **75** (one student; 5 students > 30). Portuguese: mean 3.66, median 2, max 32. The 75-absence student is a real row, not a typo (verified in the file). Charts must use a capped/log view or a banded view for absences — a linear axis to 75 flattens everything else. The dashboard reports the median (4 / 2), not just the mean.

## 2. Definitions (roadmap entry only — no models beyond what is defined here)

Reference: the two files as downloaded 2026-12-02. Unit of analysis: **subject-record** (1,044 rows); subject (Mathematics / Portuguese) is always a column, never pooled silently.

### 2.1 Outcome definitions

- **Final grade** `G3` — numeric 0–20, the outcome.
- **Pass** `pass = G3 ≥ 10`. **Fail** `fail = G3 < 10`. **At-risk** (for the intervention questions): `G3 < 10` OR (`G2 < 10` AND `absences ≥ 10`) OR (`failures ≥ 2`) — the at-risk rule is defined by the planner (§3.1), not here; the brief only fixes pass/fail.
- **Grade bands** for display: Fail 0–9, Pass 10–13, Good 14–16, Excellent 17–20 (Portuguese 0–20 scale bands, standard).

### 2.2 Relationship measures (descriptive + inferential, roadmap core skill: statistical inference)

- **Pearson r** between each of `G1`, `G2`, `absences`, `studytime` and `G3`, per subject and combined (with subject as a column). Report r with n and a 95% confidence interval (Fisher z-transform) and a two-sided p-value; **never report r without n**.
- **Group means with 95% CIs** for G3 by `studytime` (4 levels), `failures` (0–3), absence bands (0, 1–5, 6–10, 11–20, 21+), `schoolsup`, `higher`, `internet`, `sex`, `school`.
- **One-way ANOVA** (or Kruskal–Wallis if the normality check fails — the planner decides) for G3 across `studytime` levels and across `failures` levels, with the test statistic, p-value, and effect size (eta-squared). ANOVA is the inferential test for "do the group means differ"; it is **not** a predictive model.
- **Chi-square test of independence** for pass/fail vs `schoolsup` and pass/fail vs `higher` (2×2 tables), with Cramér's V. Descriptive only — support goes to weaker students, so association is not a treatment effect (§1.4).
- **Multiple regression (descriptive, OLS)** of G3 on `G1, G2, studytime, absences, failures` — reported as coefficients with standard errors and R², framed as "how much of the variation in G3 these variables account for together", **not** as a prediction system. No train/test split is promised by the roadmap entry; the classification below is the roadmap's classification skill.
- **No causal claims anywhere.** Every association is labelled "associated with", never "causes".

### 2.3 Classification (roadmap core skill: classification — descriptive scope only)

- **Task:** classify pass/fail (`G3 ≥ 10`) from the variables available **before the final grade**: `G1, G2, studytime, absences, failures` (+ `schoolsup`, `higher` as binary flags). G3 itself is never a feature.
- **Models (exactly two, both standard, both reproducible):** logistic regression and a decision tree (max_depth=3, for interpretability). **No model beyond these two** — the roadmap entry is exploratory/descriptive; the classifiers are the "classification" core skill applied to the intervention question ("which students are at risk of failing?"), not a production prediction system.
- **Evaluation:** stratified 80/20 train/test split, `random_state=42`; report accuracy, precision, recall, F1 for the **fail class** (the class that matters for intervention), and ROC-AUC. The fail class is the minority (22.03%) — report per-class metrics, never accuracy alone.
- **Honesty rule:** G2 is measured in the second period, weeks before the final — it is a legitimate early-warning signal, but the dashboard must state that a classifier using G2 is an **early-warning** tool, not a forecast from enrolment data. A G1-only variant (no G2) is reported alongside so a teacher can see what is knowable earlier in the year.
- **Intervention questions (the roadmap deliverable):** the dashboard ends with a fixed set of questions a teacher should ask for each flagged student (e.g. "Has this student had past failures? Is extra support already in place?"), generated from the student's own row — **questions, not prescriptions**. No automated "recommended action" beyond listing the student's risk factors.

### 2.4 Dashboard scope (roadmap deliverable: student outcome dashboard)

- One Streamlit dashboard: subject toggle (Mathematics / Portuguese / Combined), KPI row (n, mean G3, pass rate, fail count), grade distribution, G3 vs G1/G2 scatter, study-time and failures group means, absences band view, pass/fail classifier panel (confusion matrix + per-class metrics, both models, G1-only variant), at-risk student table (flagged rows with their risk factors), intervention-questions panel, limitations panel, footer attribution.

## 3. Fetch plan for the coder (one file, no API key, no pacing)

| Step | Detail |
|---|---|
| Download | `GET https://archive.ics.uci.edu/static/public/320/student+performance.zip` (40,735 B, md5 `b908a41a11800e011195dac372258c54`), one request, no key |
| Unzip twice | Outer zip → `student.zip` → `student-mat.csv` + `student-por.csv` + `student.txt` + `student-merge.R` |
| Raw files committed | `data/raw/student-mat.csv`, `data/raw/student-por.csv` (semicolon-separated, as downloaded, byte-identical), `data/raw/student.txt`, `data/raw/student-merge.R` — total < 100 KB, inside the data rule |
| Processed | Combined long-format `students.csv` (1,044 rows + `subject` column), per-subject and combined summaries, classifier results |
| Cache / offline | Pipeline supports `--offline` / `--use-cache` to rebuild processed data from committed raw files with no network. `data_source.json` records download date, URL, zip md5s, row counts, `synthetic: false` |
| Reproducibility | The zip md5 is recorded; a re-download must match it or the mismatch is reported, not silently accepted |

## 4. Synthetic fallback (only if UCI is unreachable at build time)

- **Trigger:** the static zip URL returns a non-200 on every attempt (the probe returned 200 three times, so this is a contingency only).
- **Parameters:** seed **42**; 1,044 synthetic rows (395 Mathematics + 649 Portuguese) with the same 33 columns, generated to mirror the probed distributions (G3 means ≈ 10.4 / 11.9, pass rates ≈ 67% / 85%, G2–G3 r ≈ 0.90, failures distribution 861/120/33/30 combined, absences means ≈ 5.7 / 3.7 with a heavy tail). Counts must be internally consistent (pass rates match the generated G3 values; correlations in the probed ranges).
- **Labelling:** files `data/raw/*_synthetic.csv`, same schema as the real files; `data_source.json` records `synthetic: true` + `seed: 42`; README + dashboard carry a visible "synthetic fallback data" label. Synthetic files must **never overwrite** real raw files.
- **Honesty rule:** synthetic rows are illustrative magnitudes for this project — no real student records are copied from any other source; the probed distributions in §1.3–§1.4 are the reference the synthetic values are calibrated against, and the README must say the numbers are synthetic.

## 5. Limitations (the roadmap's education context — each with its concrete consequence)

1. **Two schools in one Portuguese city, 2005–2006.** Consequence: nothing here generalises to other countries, school systems, or years. The dashboard is a case study of 662 students in two schools, not "how students perform".
2. **G3 = 0 for 53 students (5.1%)** — all sat the first period (G1 > 0), but 20 also scored 0 in the second period, so they stopped being graded after period 1. Consequence: the fail rate is 22.03% with them and 17.86% without them; both are reported, and the at-risk table flags them separately.
3. **Absences barely correlate with G3 linearly** (r ≈ 0.03 / −0.09). Consequence: the dashboard must not present attendance as a smooth gradient; the effect, if any, is at the extreme (11+ absences). Any "attendance matters" claim must carry the band means beside it.
4. **Study time is self-reported in 4 coarse bands** (<2 h, 2–5 h, 5–10 h, >10 h). Consequence: the flattening above 5–10 h may be a banding artefact; no dose–response curve is fitted.
5. **Extra support (`schoolsup`) goes to weaker students.** Consequence: its negative association with G3 is selection, not a treatment effect — the dashboard must say so wherever the number appears.
6. **G2 is measured weeks before G3.** Consequence: the classifier is an early-warning tool, not an enrolment-time forecast; the G1-only variant shows what is knowable earlier.
7. **366 distinct students appear in both subjects (382 merged rows).** Consequence: the combined file's 1,044 rows are not 1,044 independent students; subject-level results are reported per subject, and combined figures are labelled "subject-records", with the 662 unique-student count and the 13-attribute merge key stated.
8. **Grades are on the Portuguese 0–20 scale** with pass at 10. Consequence: bands and pass rates are scale-specific; do not translate them to letter grades or GPA without stating the conversion.
9. **No causal identification.** Consequence: every finding is an association; the intervention panel asks questions, it does not prescribe actions.

## 6. Data terms / attribution

- UCI Machine Learning Repository: https://archive.ics.uci.edu — dataset 320, DOI 10.24432/C5TG7T. Data provided for research/educational use; cite Cortez, P. & Silva, A. M. G. (2008), "Using Data Mining to Predict Secondary School Student Performance", Proceedings of 5th Annual Future Business Technology Conference, Porto, Portugal.
- Attribution line (README + `data/README.md` + dashboard footer): "Data: UCI Machine Learning Repository, Student Performance dataset (Cortez & Silva, 2008), DOI 10.24432/C5TG7T, downloaded 2026-12-02. Two secondary schools in Portugal (Gabriel Pereira, Mousinho da Silveira), 2005–2006 school year."
- The dataset contains no names, no student identifiers, and no contact details — only anonymised demographic and school attributes. No personal data beyond the published anonymised attributes is used.

## 7. Verification status

- [x] Download URL confirmed live 2026-12-02 (HTTP 200, 40,735 B, md5 `b908a41a11800e011195dac372258c54`).
- [x] Landing page + API metadata confirmed live (both HTTP 200).
- [x] Nested-zip structure confirmed (outer → `student.zip` → 2 CSVs + `student.txt` + `student-merge.R`).
- [x] Row counts verified from the files: mat 395, por 649, total 1,044.
- [x] Canonical 13-attribute merge reproduced exactly: 382 merged rows from 366 distinct overlapping students → 662 unique students.
- [x] Totals recomputed from listed counts (mat 395 + por 649 = 1,044; pass 265 + 549 = 814; fail 230; combined mean G3 11.34). **Note the trap:** a 12-attribute key over-matches at 383 — the canonical 13-attribute key is the one to use.
- [x] No missing values in either file; 33 identical columns; G3 ranges 0–20 / 0–19; absences ranges 0–75 / 0–32.
- [x] Probe correlations computed: G1–G3 +0.80/+0.83, G2–G3 +0.90/+0.92, absences–G3 +0.03/−0.09, studytime–G3 +0.10/+0.25.
- [x] G3 = 0 counts verified: mat 38, por 15, all with G1 > 0; 20 of the 53 also have G2 = 0, 33 have both G1, G2 > 0.
- [ ] College Scorecard / Census **not** probe-fetched — recorded in §1.1 as considered-and-rejected on documented grounds (key required / aggregate-only). No fetch is needed; the planner must not re-open this.
- [ ] The classifier's exact test metrics are **not** probe-measured — the coder trains and reports them; the probe's correlations are the sanity reference (a classifier far below the G2 correlation's implied signal would be re-checked once).

## 8. Handoff to the planner

**What was produced:** this brief (`research_brief.md`); probe artefacts at `~/workspace/day25_probe/` (log, summary JSON, `student.txt` copy).
**Verified numbers:** zip 40,735 B, md5 `b908a41a11800e011195dac372258c54`; mat 395 rows, por 649 rows, 1,044 subject-records, 662 unique students (366 distinct overlap, 382 merged rows, canonical 13-attr key); pass 67.09% / 84.59% / 77.97% combined; fail 230 (22.03%); G3 means 10.42 / 11.91 / 11.34; G2–G3 r +0.90/+0.92; absences–G3 r +0.03/−0.09; G3=0: 38 + 15 = 53, all with G1 > 0, 20 also with G2 = 0, 33 with both G1, G2 > 0.
**Known gaps / defects:** (1) the 12-attribute merge key over-matches by 1 (383 vs 382) — the planner must fix the canonical 13-attribute key in the plan; (2) College Scorecard/Census rejected on documented grounds (§1.1) — do not re-open; (3) classifier metrics not yet measured — coder's job.
**Next role's first step:** planner sanity-checks any minimum-support / minimum-cell rule against the per-group counts in §1.4 (smallest cell: absences 21+, n=23; studytime 4, n=62) BEFORE the coder starts, and fixes the at-risk rule and the G3=0 handling in the plan.
