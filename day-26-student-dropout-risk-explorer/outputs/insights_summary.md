# Day 26 — Student Dropout Risk Explorer: Insights

**Scope:** 4,424 students at one Portuguese higher-education
institution, 2021 data (UCI dataset 697). Target at the end of the
normal course duration: Graduate 2,209 (49.93%), Dropout 1,421
(32.12%), Enrolled 794 (17.95%). Binary dropout base rate 32.12%.
`Enrolled` is a censored outcome — still enrolled, neither graduated
nor dropped out — and the binary indicator folds it in with Graduate
as "not dropout", with the three-class view shown alongside.

## Signals (with 95% Wilson CIs, n beside every rate)

- **1st-semester approved = 0:** 79.4% dropout (n=718, CI 76.3–82.2%)
  vs 23.0% for > 0 (n=3,706) — the strongest early signal.
- **2nd-semester grade = 0:** 83.6% dropout (n=870, CI 81.0–85.9%)
  vs 19.5% for > 0 (n=3,554).
- **Tuition fees not up to date:** 86.6% dropout (n=528, CI 83.4–89.2%)
  vs 24.7% for up to date (n=3,896) — the strongest socio-economic
  signal.
- **Debtor:** 62.0% (n=503) vs 28.3% (n=3,921).
- **Scholarship holder:** 12.2% (n=1,099) vs 38.7% (n=3,325).
- **Age at enrolment:** 17–19: 21.0% (n=1,952); 20–24: 28.6%
  (n=1,334); 25–29: 57.6% (n=427); 30+: 54.1% (n=711).
- **Gender:** female 25.1% (n=2,868, CI 23.6–26.7%) vs male 45.1%
  (n=1,556, CI 42.6–47.5%).

## Statistical inference (chi-square + Cramér's V)

| Grouping | χ² | p | Cramér's V |
|---|---|---|---|
| Tuition fees up to date | 814.76 | 3.3e-179 | 0.429 |
| Age band | 404.91 | 1.9e-87 | 0.303 |
| Scholarship holder | 266.32 | 7.2e-60 | 0.245 |
| Debtor | 232.83 | 1.4e-52 | 0.229 |
| Gender | 184.08 | 6.2e-42 | 0.204 |
| Displaced | 50.87 | 9.9e-13 | 0.107 |
| Daytime/evening attendance | 28.67 | 8.6e-08 | 0.080 |
| International | 0.47 | 0.49 | 0.010 — **not significant** |
| Educational special needs | 0.03 | 0.85 | 0.003 — **not significant** |

The two non-findings (international, special needs) are reported
plainly, never hidden. Smallest expected cell 16.4 (special needs) —
above the usual ≥5 rule, so no table is collapsed.

## Classification (test n=885, 284 dropouts; dropout-class metrics)

| Model | Variant | Accuracy | Precision | Recall | F1 | ROC-AUC |
|---|---|---|---|---|---|---|
| Logistic regression | enrolment-only | 0.801 | 0.770 | 0.542 | 0.636 | 0.834 |
| Logistic regression | full | 0.893 | 0.883 | 0.768 | 0.821 | 0.929 |
| Decision tree (depth 3) | enrolment-only | 0.772 | 0.860 | 0.345 | 0.492 | 0.776 |
| Decision tree (depth 3) | full | 0.860 | 0.828 | 0.711 | 0.765 | 0.892 |

The full variant is an **early-warning** tool, not an enrolment-time
forecast — semester performance is measured after enrolment. The
enrolment-only variant shows what is knowable at enrolment.
Three-class confusion (logistic regression, full; rows true Dropout /
Enrolled / Graduate): [[214, 31, 39], [43, 61, 55], [17, 20, 405]] —
Enrolled is the hardest class to separate (61/159 correct), as
expected for a censored outcome.

## Fairness (logistic regression, full variant, full scope n=4,424)

| Grouping | Demographic-parity diff | Equal-opportunity diff |
|---|---|---|
| Gender | 0.199 | 0.071 |
| Age band | 0.388 | 0.271 |
| Scholarship holder | 0.269 | 0.268 |
| Debtor | 0.400 | 0.163 |
| Tuition fees up to date | 0.721 | 0.322 |
| Displaced | 0.123 | 0.149 |
| Daytime/evening attendance | 0.127 | 0.115 |
| International | 0.022 | 0.007 |
| Educational special needs | 0.021 | 0.111 |

The indicator's predicted-positive rates track the observed gaps
closely (that is what the model was trained to do), while its recall
gaps are smaller for gender (0.071) than for age (0.271) and
scholarship (0.268). Test-scope cross-checks (n=885) agree: gender
parity 0.227 / opportunity 0.069; age parity 0.405 / opportunity
0.266. Gaps are descriptive disparities in the data and the model,
not proof of bias and not a reason to act against any group.

## Risk bands and flagged students

Primary model (logistic regression, full variant, re-trained on all
4,424 students): low (<20%) 2,579 students, 5.74% observed dropout;
medium (20–50%) 624 students, 31.57%; high (>50%) **1,221 students
(27.60%), 88.12% observed dropout**. The flag is in-sample for the
re-trained model; the test-set metrics above are the generalisation
evidence. Most common risk factors among the flagged: no scholarship
1,140; no 2nd-semester grade 737; age 25+ 594; no 1st-semester
approved units 571; tuition not up to date 481; debtor 317; evening
attendance 188. Three flagged students carry none of the seven
listed factors (`none_listed` in `at_risk.csv`).

## Finding 1 — Semester-1 approval is the strongest early signal

Approving zero units in semester 1 separates students sharply: 79.4%
of those 718 students drop out, against 23.0% of the 3,706 who
approved at least one unit. A zero second-semester grade is nearly as
sharp (83.6%, n=870). The first check-in a support officer makes
should be with students who finish semester 1 with nothing approved.

## Finding 2 — Tuition status is the strongest socio-economic signal

Students whose tuition is not up to date drop out at 86.6% (n=528,
χ²=814.76, Cramér's V=0.429 — the largest effect in the data), against
24.7% for students up to date. Debt (62.0%) and no scholarship
(38.7% vs 12.2%) point the same way: financial strain tracks dropout
far more strongly than gender, displacement, or daytime/evening
attendance. These are associations, not causes — and never a reason
to penalise a student for owing money.

## Finding 3 — Most of the signal arrives after enrolment

The enrolment-only model (logistic regression AUC 0.834, dropout
recall 0.542) is much weaker than the full model (AUC 0.929, recall
0.768); the decision tree shows the same gap (AUC 0.776 vs 0.892).
What is knowable at enrolment — age, scholarship, debtor, tuition,
gender — identifies barely half the eventual dropouts. The semester
data is what turns the indicator into a usable early-warning tool,
which is why it must be framed as early warning, never as an
enrolment-time forecast.

## Recommendation — what a support officer should check first

For a flagged student, check in this order: (1) tuition and debtor
status — is there a payment plan, fee waiver, hardship fund, or
financial counselling the student has not been offered; (2) semester-1
approved units — has the student met an academic advisor about what
blocked them; (3) whether the student is still attending in semester
2. Ask what support the student needs; do not prescribe action
against them, and never use the flag — or any group gap — to screen
or stereotype a student.

## Limitations (short form — full text in ETHICS_AND_LIMITATIONS.md)

1. One Portuguese higher-education institution, one dataset (created
   2021) — nothing here generalises to other countries, institutions,
   or years.
2. `Enrolled` is a censored outcome (17.95%) — the binary indicator
   folds it in with `Graduate` as "not dropout"; the three-class view
   is shown alongside so the folding is visible.
3. Semester performance is measured after enrolment — the full model
   is an early-warning tool, not an enrolment-time forecast.
4. Macro variables (unemployment, inflation, GDP) have only 9–10
   distinct values — cohort-level context, not per-student
   measurements; excluded from both model variants.
5. Group gaps are descriptive, not causal — they describe who drops
   out more often in this data; they must never be used to penalise,
   screen, or stereotype a student.
6. Thin groups must not carry a rate — marital levels with n < 30
   pool into "other" (n=35); non-Portuguese nationalities pool into
   "non-Portuguese" (n=110); course 33 (n=12) is omitted; test-scope
   international-yes (n=26) and special-needs-yes (n=10) are omitted.
7. The data contains no names, no student identifiers, and no contact
   details — a risk score must never be attached to an identifiable
   student.
8. No causal identification — every finding is an association.
9. The flag is the shipped indicator's output on the full cohort
   (in-sample for the re-trained model) — the test-set metrics are the
   generalisation evidence.
10. Fairness gaps are descriptive disparities in the data and the
    model, not proof of bias and not a reason to act against any group.

Every number above is traceable to `data/processed/students.csv`,
`summaries.csv`, `inference.csv`, `classifier_metrics.csv`,
`fairness.csv`, `risk_bands.csv`, and `at_risk.csv`.
