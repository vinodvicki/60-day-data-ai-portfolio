# Day 25 — Student Performance Analytics

> **60-Day Data Analytics + AI Portfolio, Day 25.**
> How do attendance, past grades, and study behaviour relate to final
> academic outcomes — and which students should a teacher intervene with
> first, on what evidence?

## Problem

For secondary-school students in two Portuguese schools, how do attendance
(absences), past grades (G1, G2), and study behaviour (study time, past
failures) relate to the final grade G3 — and which students are at risk of
failing? The deliverable is a student outcome dashboard and a set of
intervention questions generated from each flagged student's own record.

## Dataset

- **Source:** UCI Machine Learning Repository, dataset 320 "Student
  Performance" (Cortez & Silva, 2008), DOI 10.24432/C5TG7T.
- **Download:** `https://archive.ics.uci.edu/static/public/320/student+performance.zip`
  (40,735 bytes, md5 `b908a41a11800e011195dac372258c54`), fetched 2026-12-02.
  The zip is nested — it contains `student.zip`, which holds the two CSVs.
- **Rows:** 1,044 subject-records — 395 Mathematics + 649 Portuguese —
  from **662 unique students** (366 distinct students appear in both
  files — 382 merged rows — identified by the
  canonical 13-attribute merge key in `student-merge.R`). 33 columns each,
  semicolon-separated, no missing values.
- **Grades:** G1 (first period), G2 (second period), G3 (final), on the
  Portuguese 0–20 scale. Pass mark G3 ≥ 10.
- **Licence / attribution:** UCI data for research/educational use; cite
  Cortez, P. & Silva, A. M. G. (2008), "Using Data Mining to Predict
  Secondary School Student Performance". The dataset is anonymised — no
  names or student identifiers.
- College Scorecard and Census were considered and rejected (API key
  required / aggregate-only — see `research_brief.md` §1.1); UCI is the
  only suggested source with student-level attendance, grades, and study
  behaviour.

## Tools

Python 3.12.3, pandas 3.1.1, numpy 2.5.5, matplotlib 3.11.2,
scikit-learn 1.9.1, scipy 1.18.1, streamlit 1.67.0, requests 2.34.2.
See [requirements.txt](requirements.txt). OLS uses numpy `lstsq`;
inference uses scipy — no statsmodels dependency.

## Method

1. **Download once, verify the md5, unzip twice** (`src/data_pipeline.py`
   `--live`); rebuild offline from the committed raws with `--offline`.
2. **Combine** the two files into one long-format table (1,044 rows) with
   derived columns: pass (G3 ≥ 10), grade band, G3 = 0 flag, absence band,
   at-risk flag. Load the same table into SQLite
   (`data/processed/students.sqlite`) and run the four canonical SQL
   queries in `src/sql_queries.py`, verified against the CSV summaries.
3. **Relationships:** Pearson r with 95% CIs (Fisher z) per subject and
   combined; group means with 95% CIs by study time, past failures,
   absence band, support, and more.
4. **Inference:** one-way ANOVA (+ Kruskal–Wallis cross-check) for study
   time and failures; chi-square for pass/fail vs extra support and vs
   wanting higher education; descriptive OLS of G3 on G1, G2, study time,
   absences, failures (R², coefficients with standard errors).
5. **Classification:** logistic regression and a decision tree
   (max_depth=3), stratified 80/20 split, seed 42, on pre-final variables
   only (G3 is never a feature). A G1-only variant shows what is knowable
   earlier in the year.
6. **At-risk rule (fixed, transparent):** fail (G3 < 10), or G2 < 10 with
   10+ absences, or 2+ past failures — 258 of 1,044 (24.71%) flagged.
   Intervention questions are generated deterministically from each
   flagged student's own row.

## Key insights

- **Past grades dominate.** G2 correlates r = 0.91 with the final grade
  (95% CI [0.90, 0.92], n=1,044); G1 r = 0.81. The OLS R² is 0.84 with a
  G2 coefficient of 0.96.
- **Attendance has no linear relationship with outcomes.** Absences vs G3:
  r = −0.05, 95% CI [−0.11, 0.02], p = 0.14. The only visible dip is at
  11+ absences (mean ≈ 10.4 vs 11.9 for 1–5 absences) — an extreme effect,
  not a gradient.
- **Past failures are the strongest behavioural signal.** Mean G3 falls
  from 12.06 (0 failures, n=861) to 6.80 (3 failures, n=30); ANOVA
  F = 68.43, p < 1e-40, eta² = 0.165.
- **Study time helps up to 5–10 hours a week** (mean 12.49) and then
  flattens (12.27 above 10 hours) — possibly a banding artefact, since
  study time is self-reported in 4 coarse bands.
- **Pass rates differ sharply by subject:** Mathematics 67.09% (265/395),
  Portuguese 84.59% (549/649), combined 77.97% (814/1,044). Fail rate is
  22.03% with the 53 G3 = 0 students, 17.86% without them.
- **Mean final grade (G3):** Mathematics 10.42, Portuguese 11.91,
  combined 11.34.
- **Classifiers work as early warning, not forecasts.** Logistic
  regression (G1+G2): accuracy 0.928, fail-recall 0.826, AUC 0.972.
  Decision tree: accuracy 0.943, fail-recall 0.826, AUC 0.970. The
  G1-only variants are weaker (AUC 0.929 / 0.911) — G2 carries most of
  the signal, and G2 is measured weeks before the final.
- **Extra support is not a treatment effect.** Students with extra
  educational support average lower grades (10.49 vs 11.45) because
  support goes to weaker students; chi-square p = 0.31.

See [outputs/insights_summary.md](outputs/insights_summary.md) for the full
brief, and [notebooks/analysis.ipynb](notebooks/analysis.ipynb) for the
reproducible analysis.

## Visuals

![Grade distribution](outputs/charts/01_grade_distribution.png)
*Final grade (G3) distribution by subject. Pass mark 10 shown dashed.
Mathematics passes at 67.1%, Portuguese at 84.6%. The G3 = 0 bar is
labelled separately (38 Mathematics, 15 Portuguese).*

![Relationships](outputs/charts/02_relationships.png)
*Left: G3 vs G2 — past grades track the final grade (r = 0.91, n=1,044).
Right: mean G3 by absence band with 95% CIs — no smooth gradient;
linear r = −0.05, p = 0.14.*

![Group means](outputs/charts/03_group_means.png)
*Mean G3 with 95% CIs by weekly study time, past class failures, and
absence band (combined, n=1,044). The failures gradient is steep; study
time flattens above 5–10 hours.*

![Classifier](outputs/charts/04_classifier.png)
*Left: confusion counts on the test set (n=209, 46 fail), G1+G2 variant.
Right: ROC curves for both models × both variants. The fail class is the
minority — its precision/recall are the numbers that matter.*

## Dashboard

![Student outcome dashboard](screenshots/dashboard.png)
*The Streamlit dashboard: subject toggle, KPIs, grade distribution,
correlations, group means, classifier panel, at-risk table with
intervention questions, and limitations — always visible.*

Run it locally:

```bash
streamlit run src/app.py
```

## How to run

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m src.data_pipeline --live      # download + build (verifies md5)
python -m src.data_pipeline --offline   # rebuild from committed raws
python -m src.make_charts               # redraw the 4 charts
pytest --cov=src --cov-fail-under=30
python -m jupyter nbconvert --to notebook --execute notebooks/analysis.ipynb
streamlit run src/app.py
```

## Validation

- pytest: **51 passed** from the day folder and from the repo root,
  coverage **81.11%** over `src/` (threshold 30). Black, ruff, and mypy
  clean. Notebook `nbconvert` exit 0, 20 cells, 0 errors — including from
  a copy without `data/raw/`. Orchestrator `validate` 11/11.
- Streamlit smoke test on port 8504: HTTP 200 on `/` and
  `/_stcore/health`, real dashboard screenshot
  `screenshots/dashboard.png` (1280×4663, 649,592 bytes).
- One metric hand-validated from the committed CSVs (recorded in
  `test_report.md` by the tester).
- Pipeline `--offline` reproduces the processed CSVs byte-identically
  from the committed raws; `data_source.json` is never clobbered by an
  offline run.
- SQL queries verified against the CSV summaries exactly (pass rates,
  group means, at-risk counts 140 Mathematics / 118 Portuguese).
- Notebook runs top-to-bottom with 0 errors, including from a copy
  without `data/raw/`.

## Limitations

1. Two schools in one Portuguese city, 2005–2006 — a case study of 662
   students, not a general claim about students.
2. G3 = 0 for 53 students (5.1%) — all sat the first period (G1 > 0),
   but 20 also scored 0 in the second period, so they stopped being
   graded after period 1. Fail rate is 22.03% with them, 17.86% without
   them.
3. Absences barely correlate with G3 linearly (r ≈ −0.05, p = 0.14) — no
   smooth-gradient claim; any effect is at the extreme (11+ absences).
4. Study time is self-reported in 4 coarse bands — the flattening above
   5–10 hours may be a banding artefact.
5. Extra support (`schoolsup`) goes to weaker students — its negative
   association is selection, not a treatment effect.
6. G2 is measured weeks before G3 — the classifier is an early-warning
   tool, not an enrolment-time forecast.
7. 366 distinct students appear in both subjects (382 merged rows) —
   combined figures are subject-records, not independent students.
8. Grades are on the Portuguese 0–20 scale, pass at 10 — bands and pass
   rates are scale-specific.
9. No causal identification — every finding is an association; the
   intervention panel asks questions, it does not prescribe actions.

## Files

- `data/raw/` — `student-mat.csv` (395 rows), `student-por.csv`
  (649 rows), `student.txt`, `student-merge.R` (as downloaded).
- `data/processed/` — `students.csv` (1,044 rows), `summaries.csv`,
  `correlations.csv`, `inference.csv`, `classifier_metrics.csv`,
  `at_risk.csv` (258 rows), `students.sqlite` (1,044 rows).
- `data/data_source.json` — download date, URL, zip md5s, row counts,
  overlap (366 distinct / 382 merged rows / 662 unique), merge key.
- `src/` — `data_pipeline.py`, `stats.py`, `classify.py`,
  `sql_queries.py`, `make_charts.py`, `app.py`.
- `notebooks/analysis.ipynb` — reproducible analysis (20 cells).
- `outputs/charts/` — the 4 charts above.
- `screenshots/dashboard.png` — real dashboard capture.

## License

MIT — see [LICENSE](LICENSE). Copyright (c) 2026 Victor.
