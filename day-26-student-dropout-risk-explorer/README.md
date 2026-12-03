# Day 26 — Student Dropout Risk Explorer

> **60-Day Data Analytics + AI Portfolio, Day 26.**
> Which signals — at enrolment and after the first two semesters — are
> associated with dropping out, and does the risk indicator treat
> student groups fairly?

## Problem

For students at one higher-education institution in Portugal, which
signals available at enrolment — and after the first two semesters —
are associated with dropping out, and does the risk indicator treat
student groups fairly? The audience is a university student-support
officer, counsellor, or education analyst deciding where to focus
limited early-support time: which students to check in with first,
and whether the tool they use to pick those students is itself fair.
This is an analytics prototype on 2021 data from one institution — a
case study of 4,424 students, not a general claim about why students
drop out.

## Dataset

- **Source:** UCI Machine Learning Repository, dataset 697, "Predict
  Students' Dropout and Academic Success" (Realinho, Martins, Machado
  & Baptista, 2021). DOI: 10.24432/C5MC89. CC BY 4.0.
- **Endpoint:** `https://archive.ics.uci.edu/static/public/697/data.csv`
  — one `GET`, no key, no login. Downloaded 2026-12-03 (495,642 bytes,
  md5 `9471116fe2990555ad12ecb543b3f792`). The static zip was **not**
  used: its `data.csv` is a different format (semicolon-separated,
  different header casing, trailing tab in one header).
- **Encoding:** UTF-8 with BOM — read with `encoding="utf-8-sig"`.
- **Scope:** 4,424 rows = 4,424 students, 37 columns (36 features +
  `Target`), single file, no merge, 0 missing values, 0 duplicate
  rows. Target: Graduate 2,209 (49.93%), Dropout 1,421 (32.12%),
  Enrolled 794 (17.95%). Binary dropout base rate 32.12%.
- **Considered and rejected:** College Scorecard (HTTP 403 without a
  key; institution-level aggregates only) and U.S. Census (HTTP 302;
  geography-level aggregates only) — neither contains student-level
  dropout outcomes. See `data/README.md`.
- **Attribution:** "Data: UCI Machine Learning Repository, Predict
  Students' Dropout and Academic Success dataset (Realinho, Martins,
  Machado & Baptista, 2021), DOI 10.24432/C5MC89, downloaded
  2026-12-03. Students enrolled in undergraduate degrees at one
  higher-education institution in Portugal."

## Tools

Python 3.12.3; pandas 3.1.1, numpy 2.5.5, matplotlib 3.11.2,
scikit-learn 1.9.1, scipy 1.18.1, streamlit 1.67.0, requests 2.34.2
(pinned in `requirements.txt`). Dev tooling: ruff 0.17.4, black
26.10.1, mypy 2.4.1, pytest 9.2.0 + pytest-cov 7.1.0.

## Method

- **Outcome:** binary dropout indicator (`dropout = 1` if
  `Target == "Dropout"`), base rate 32.12%. `Enrolled` is a censored
  outcome (still enrolled at the end of the normal course duration);
  the three-class confusion matrix is reported alongside every binary
  metric so the folding is visible.
- **Inference:** group dropout rates with 95% Wilson CIs (n beside
  every rate); chi-square tests of independence with Cramér's V for
  dropout vs 8 binary groups + age band. No rate is reported for any
  group with n < 30 (marital levels pool to "other", n=35;
  nationalities pool to "non-Portuguese", n=110; course 33, n=12, is
  omitted).
- **Classification:** exactly two models — logistic regression
  (`max_iter=1000`) and decision tree (`max_depth=3`) — in two
  variants, enrolment-only (21 features) and full (33 features,
  adding 1st/2nd-semester performance). Stratified 80/20 train/test
  split, `random_state=42` (test n=885, 284 dropouts). The three macro
  variables (unemployment, inflation, GDP) are excluded from both
  variants: cohort-level context with only 9–10 distinct values, not
  per-student measurements. Per-class dropout metrics are the
  headline, never accuracy alone.
- **Fairness:** 9 groupings (gender, age band, scholarship, debtor,
  tuition, displaced, daytime/evening, international, special needs);
  per-group observed vs predicted-positive rates and dropout-class
  recall, with demographic-parity and equal-opportunity differences,
  in full scope (model re-trained on all data) and test scope
  (held-out cross-check). Gaps are descriptive disparities, not proof
  of bias.
- **Risk indicator:** logistic regression, full variant, re-trained on
  all 4,424 students. Bands: low < 20%, medium 20–50%, high > 50%
  predicted dropout probability; the high band is the at-risk flag.
  Each flagged student carries deterministic risk-factor labels from
  their own row.
- **SQL:** the students table lives in `data/processed/students.sqlite`
  (4,424 rows, 41 columns); the notebook runs the 4 canonical queries
  in `src/sql_queries.py` live against it, and the pipeline verifies
  the SQL results match the CSV summaries exactly.

## Key insights

- **Semester-1 approval is the strongest early signal:** approving
  zero units in semester 1 → 79.4% dropout (n=718); a zero
  second-semester grade → 83.6% (n=870).
- **Tuition status is the strongest socio-economic signal:** tuition
  not up to date → 86.6% dropout (n=528, χ²=814.76, Cramér's V=0.429);
  debtor 62.0% vs 28.3%; scholarship holder 12.2% vs 38.7%.
- **Most of the signal arrives after enrolment:** logistic regression
  AUC 0.834 enrolment-only vs 0.929 full (dropout F1 0.636 vs 0.821,
  dropout recall 0.542 vs 0.768); decision tree AUC 0.776 vs 0.892. The full model is an
  early-warning tool, not an enrolment-time forecast.
- **Fairness:** the indicator's predicted-positive rates track the
  observed gaps closely; recall gaps are smaller for gender (0.071)
  than for age (0.271) and scholarship (0.268). Tuition parity 0.721
  is the largest gap. International (p=0.49) and special needs
  (p=0.85) show no significant association with dropout.
- **Risk bands:** low 2,579 students (5.74% observed dropout); medium
  624 (31.57%); high **1,221 (27.60%), 88.12% observed dropout**.
- Full findings, 3 findings + 1 recommendation, and the limitations
  short form: see [outputs/insights_summary.md](outputs/insights_summary.md).

## Visuals

![Target distribution](outputs/charts/01_target_distribution.png)

![Dropout rate by signal](outputs/charts/02_signals.png)

![Fairness panel](outputs/charts/03_fairness.png)

![Classifier panel](outputs/charts/04_classifier.png)

![Dashboard preview](screenshots/dashboard.png)

## How to run

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m src.data_pipeline --live     # one GET, md5-verified
python -m src.data_pipeline --offline  # rebuild from the committed raw
python -m src.make_charts              # renders outputs/charts/*.png
pytest tests/ -q                        # pytest --cov=src --cov-fail-under=30
streamlit run src/app.py                # dashboard (fresh port 8502+ for smoke)
```

## Validation

- pytest: **55 passed** from the day folder and from the repo root,
  coverage **80.27%** over `src/` (threshold 30). Black, ruff, and mypy
  clean. Notebook `nbconvert` exit 0, 21 cells, 0 errors — including from
  a copy without `data/raw/`. Orchestrator `validate` 11/11. The offline
  rebuild check compares `at_risk.csv` with a 1e-6 tolerance on predicted
  probabilities and `students.sqlite` by content (schema, row count,
  per-column value multisets; 1e-6 tolerance on REAL columns) instead of
  by file bytes — CI fixes,
  2026-12-03: a last-decimal solver difference on the CI runner flipped
  one published probability digit, and the SQLite file bytes vary with
  the library version stamped in the header — see
  `tests/test_pipeline.py`).
- Streamlit smoke test on port 8503: HTTP 200 on `/` and
  `/_stcore/health`, real dashboard screenshot
  `screenshots/dashboard.png` (1280×6157, 841,204 bytes, md5
  `907f0dfbbe8b311160b201d0e01813f3`).
- One metric hand-validated from the committed CSVs: binary dropout rate
  32.12% (1,421/4,424), recorded in `test_report.md` by the tester.
- Pipeline `--offline` reproduces the processed CSVs byte-identically
  from the committed raw; `data_source.json` is never clobbered by an
  offline rebuild.

## Limitations

Full text: [ETHICS_AND_LIMITATIONS.md](ETHICS_AND_LIMITATIONS.md).
Short form:

- One Portuguese higher-education institution, one dataset (created
  2021) — nothing here generalises to other countries, institutions,
  or years.
- `Enrolled` (17.95%) is a censored outcome — the binary indicator
  folds it in with `Graduate` as "not dropout"; the three-class view
  is shown alongside.
- Semester performance is measured after enrolment — the full model is
  an early-warning tool, not an enrolment-time forecast.
- Macro variables have only 9–10 distinct values — cohort-level
  context, never personal risk factors, excluded from both variants.
- Group gaps are descriptive, not causal — they describe who drops out
  more often in this data; they must never be used to penalise, screen,
  or stereotype a student. The risk indicator is a prompt for support,
  not a judgement.
- Thin groups must not carry a rate (n < 30: pool or omit with the n
  stated).
- The data contains no names, no student identifiers, and no contact
  details — a risk score must never be attached to an identifiable
  student.
- No causal identification — every finding is an association.
- The flag is the shipped indicator's output on the full cohort
  (in-sample for the re-trained model) — the test-set metrics are the
  generalisation evidence.
- Fairness gaps are descriptive disparities in the data and the model,
  not proof of bias and not a reason to act against any group.

## License

MIT — see [LICENSE](LICENSE). Copyright (c) 2026 Victor.
