# Data provenance — Day 25 Student Performance Analytics

## Source

- **Provider:** UCI Machine Learning Repository, dataset 320 "Student
  Performance" (Cortez & Silva, 2008), DOI 10.24432/C5TG7T.
- **Endpoint:** `https://archive.ics.uci.edu/static/public/320/student+performance.zip`
  — one GET, no key, no login, no rate limit observed.
- **Access date:** 2026-12-02. **Window:** 2005–2006 school year, two
  secondary schools in Portugal (Gabriel Pereira, Mousinho da Silveira).
- **Licence / attribution:** UCI data for research/educational use; cite
  Cortez, P. & Silva, A. M. G. (2008). The dataset is anonymised — no
  names or student identifiers. Attribution line: "Data: UCI Machine
  Learning Repository, Student Performance dataset (Cortez & Silva, 2008),
  DOI 10.24432/C5TG7T, downloaded 2026-12-02."

## Fetch outcome

- Outer zip: 40,735 bytes, md5 `b908a41a11800e011195dac372258c54` (verified
  at download; the pipeline refuses a mismatched file).
- **Nested zip:** the outer zip contains only `student.zip` (20,478 bytes,
  md5 `cbb2b0deb4c00e8edda91dd43c2a793f`), which contains the two CSVs,
  `student.txt`, and `student-merge.R`. Unzip twice — a single unzip does
  NOT yield the CSVs.
- The UCI API (`/api/dataset?id=320`) reports `num_instances: 649` — that
  counts only the Portuguese file. The static zip is the source for both
  files; the API `data.csv` is a single file, not both.
- College Scorecard (key required, institution-level only) and Census
  (aggregate geography-level only) were considered and rejected — see
  `research_brief.md` §1.1.

## Row counts and coverage

| File | Rows | Columns | Separator |
|---|---|---|---|
| `student-mat.csv` (Mathematics) | 395 | 33 | `;` |
| `student-por.csv` (Portuguese) | 649 | 33 | `;` |
| **Total subject-records** | **1,044** | 33 | — |

- Columns identical in both files, same order (see the codebook below).
- No missing values in either file (verified: 0 nulls).
- **Overlap:** 366 distinct students appear in both files (382 merged
  rows — the key is not unique within a file: mat has 4 duplicated keys,
  por has 12), identified by the
  canonical 13-attribute merge key from `student-merge.R` (`school, sex,
  age, address, famsize, Pstatus, Medu, Fedu, Mjob, Fjob, reason, nursery,
  internet`) — reproduced exactly. Unique students: 395 + 649 − 382 =
  **662** (391 + 637 − 366 checks too). A 12-attribute key over-matches
  at 383 merged rows (one false pair) and must never be used.
- **Pass rates (G3 ≥ 10):** Mathematics 265/395 = 67.09%, Portuguese
  549/649 = 84.59%, combined 814/1,044 = 77.97%. Fail: 230/1,044 = 22.03%.
- **G3 = 0:** 38 Mathematics + 15 Portuguese = 53 students (5.1%). All
  53 have G1 > 0 (they sat the first period), but 20 of them also score
  G2 = 0 — they stopped being graded after the first period; only 33 sat
  both earlier periods and then scored 0 on the final. Kept and flagged
  (`g3_zero`), never dropped. Fail rate without them: 17.86%.
- **Absences:** Mathematics mean 5.71, median 4, max 75 (one student);
  Portuguese mean 3.66, median 2, max 32. The 75 is a real row, not a typo.

## Codebook (from student.txt)

1. `school` — student's school ("GP" Gabriel Pereira, "MS" Mousinho da Silveira)
2. `sex` — "F" / "M"
3. `age` — 15 to 22
4. `address` — home address type ("U" urban, "R" rural)
5. `famsize` — "LE3" (≤3) / "GT3" (>3)
6. `Pstatus` — parent's cohabitation ("T" together, "A" apart)
7. `Medu` — mother's education (0 none, 1 primary, 2 5th–9th grade, 3 secondary, 4 higher)
8. `Fedu` — father's education (same scale)
9. `Mjob` — mother's job (teacher, health, services, at_home, other)
10. `Fjob` — father's job (same)
11. `reason` — reason to choose this school (home, reputation, course, other)
12. `guardian` — mother / father / other
13. `traveltime` — home-to-school travel (1 <15 min, 2 15–30 min, 3 30 min–1 h, 4 >1 h)
14. `studytime` — weekly study time (1 <2 h, 2 2–5 h, 3 5–10 h, 4 >10 h)
15. `failures` — past class failures (0–3)
16. `schoolsup` — extra educational support (yes/no)
17. `famsup` — family educational support (yes/no)
18. `paid` — extra paid classes in the subject (yes/no)
19. `activities` — extra-curricular activities (yes/no)
20. `nursery` — attended nursery school (yes/no)
21. `higher` — wants higher education (yes/no)
22. `internet` — internet access at home (yes/no)
23. `romantic` — with a romantic relationship (yes/no)
24. `famrel` — quality of family relationships (1 very bad – 5 excellent)
25. `freetime` — free time after school (1 very low – 5 very high)
26. `goout` — going out with friends (1 very low – 5 very high)
27. `Dalc` — workday alcohol consumption (1 very low – 5 very high)
28. `Walc` — weekend alcohol consumption (1 very low – 5 very high)
29. `health` — current health status (1 very bad – 5 very good)
30. `absences` — number of school absences (0–93)
31. `G1` — first period grade (0–20)
32. `G2` — second period grade (0–20)
33. `G3` — final grade (0–20, outcome target)

Derived columns in `data/processed/students.csv`: `subject`
(Mathematics/Portuguese), `pass` (G3 ≥ 10), `grade_band` (Fail 0–9, Pass
10–13, Good 14–16, Excellent 17–20), `g3_zero` (G3 = 0), `abs_band`
(0 / 1–5 / 6–10 / 11–20 / 21+), `at_risk` (fail, or G2 < 10 with 10+
absences, or 2+ past failures).

## Processed files

- `students.csv` — 1,044 rows, 39 columns (33 source + subject + 5 derived).
- `summaries.csv` — group means + 95% CIs + pass rates (69 rows: 8
  groupings × 3 scopes).
- `correlations.csv` — Pearson r + 95% CI + p (12 rows: 4 variables × 3 scopes).
- `inference.csv` — ANOVA, Kruskal–Wallis, chi-square, OLS (13 rows).
- `classifier_metrics.csv` — 2 models × 2 variants (4 rows).
- `at_risk.csv` — 258 flagged subject-records with risk factors + questions.
- `students.sqlite` — table `students`, 1,044 rows, 34 columns (33 source
  + subject). The four canonical SQL queries live in `src/sql_queries.py`.
- `data_source.json` — download date, URL, zip md5s, row counts, overlap,
  merge key, `synthetic: false`.

## Commit rule for data files

- Small raw data IS committed: files under 1 MB each (under 5 MB per day
  folder) are part of the deliverable — `.gitignore` must NOT exclude
  `data/`. This day's committed data: 4 raw files (~153 KB) + 6 processed
  CSVs (~285 KB) + SQLite (~152 KB) — well under the limits.
- Synthetic fallback output (`data/raw/*_synthetic.csv`, seed 42) is
  git-ignored and is only written if the UCI download fails on every
  attempt. It was not needed: the live download succeeded.
- Re-fetch: `python -m src.data_pipeline --live` (verifies the outer zip
  md5). Rebuild offline: `python -m src.data_pipeline --offline`
  (byte-identical processed CSVs; `data_source.json` untouched).

## Manual validation (one metric, by hand)

Recorded in `test_report.md` by the tester (one figure recomputed by hand
from the committed CSVs).

## Versions used for this build

Python 3.12.3; pandas 3.1.1, numpy 2.5.5, matplotlib 3.11.2,
scikit-learn 1.9.1, scipy 1.18.1, streamlit 1.67.0, requests 2.34.2,
pytest 9.2.0, pytest-cov 7.1.0, jupyter 1.1.1, nbformat 5.11.1.
