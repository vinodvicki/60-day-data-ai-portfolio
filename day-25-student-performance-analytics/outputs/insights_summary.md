# Day 25 — Student Performance Analytics: Insights

**Data:** UCI Student Performance dataset (Cortez & Silva, 2008), 1,044
subject-records (395 Mathematics + 649 Portuguese) from 662 students in
two Portuguese secondary schools, 2005–2006. Pass mark G3 ≥ 10 on the
0–20 scale. Every number below is traceable to the committed CSVs in
`data/processed/` (see the table at the end).

## Headline numbers

- **Pass rates:** Mathematics 67.09% (265/395), Portuguese 84.59%
  (549/649), combined 77.97% (814/1,044). Fail: 230/1,044 = 22.03% —
  17.86% without the 53 students who scored G3 = 0.
- **Mean final grade (G3):** Mathematics 10.42, Portuguese 11.91,
  combined 11.34.
- **At-risk (fixed rule):** 258/1,044 = 24.71% flagged — 140 Mathematics
  (35.4%), 118 Portuguese (18.2%). 28 flagged students still pass.

## Finding 1 — Past grades dominate; G2 alone carries the outcome

G2 (second-period grade) correlates r = 0.91 with the final grade (95% CI
[0.90, 0.92], n=1,044); G1 r = 0.81 (95% CI [0.79, 0.83]). The descriptive
OLS of G3 on G1, G2, study time, absences, and past failures has R² = 0.84,
with a G2 coefficient of 0.96 (SE 0.03) and a G1 coefficient of 0.13
(SE 0.03). In plain terms: by the second period, the final grade is
largely set — a teacher who waits for the final exam to identify struggling
students is months too late. This is an association, not a cause: G2 and
G3 measure the same student's performance weeks apart.

## Finding 2 — Attendance has no linear relationship with outcomes

Absences vs G3: r = −0.05, 95% CI [−0.11, 0.02], p = 0.14 (combined,
n=1,044) — not significant, in either subject (Mathematics +0.03,
Portuguese −0.09). The band means tell the same story: 0 absences 10.89,
1–5 absences 11.91, 6–10 absences 11.67, 11–20 absences 10.35, 21+
absences 10.44. Students with no absences do *worse* than students with
a few — the pattern is not a gradient. The honest reading is that
attendance matters at the extreme (11+ absences, n=115 combined, mean
≈ 10.4) and not as a smooth "more absences = lower grades" rule. Any
attendance policy built on this data should target chronic absence, not
marginal absence counts.

## Finding 3 — Past failures are the strongest behavioural signal; study time plateaus

Mean G3 by past class failures: 0 failures 12.06 (n=861), 1 failure 8.43
(n=120), 2 failures 7.49 (n=33), 3 failures 6.80 (n=30). ANOVA F = 68.43,
p < 1e-40, eta² = 0.165 — a large effect by any standard, and the
Kruskal–Wallis cross-check agrees (p < 1e-30). Study time helps up to
5–10 hours a week (mean 12.49, n=162) and then flattens (12.27 above 10
hours, n=62); ANOVA F = 10.37, p = 9.9e-07, eta² = 0.029 — real but
small, and the flattening may be a banding artefact (study time is
self-reported in 4 coarse bands). Extra educational support goes to
weaker students (mean 10.49 with support vs 11.45 without; chi-square
p = 0.31) — selection, not a treatment effect, and it must never be read
as "support hurts grades".

## Classification — early warning works, and G2 carries it

Pass/fail from pre-final variables only (stratified 80/20 split, seed 42,
test n=209, 46 fail):

| Model | Variant | Accuracy | Fail precision | Fail recall | Fail F1 | ROC-AUC |
|---|---|---|---|---|---|---|
| Logistic regression | G1+G2 | 0.928 | 0.844 | 0.826 | 0.835 | 0.972 |
| Decision tree (depth 3) | G1+G2 | 0.943 | 0.905 | 0.826 | 0.864 | 0.970 |
| Logistic regression | G1-only | 0.876 | 0.692 | 0.783 | 0.735 | 0.929 |
| Decision tree (depth 3) | G1-only | 0.861 | 0.673 | 0.717 | 0.695 | 0.911 |

Both models catch 38 of 46 failing students (recall 0.826) with G2
included. The G1-only variants are weaker (AUC 0.91–0.93 vs 0.97) — most
of the early-warning signal arrives with the second-period grade. G2 is
measured weeks before the final, so this is an early-warning tool, not an
enrolment-time forecast.

## Intervention questions

258 flagged students, each with questions generated from their own row.
Trigger counts: failed (G3 < 10) 230; G2 < 10 with 10+ absences 59; 2+
past failures 63. The most common questions: "Who owns the follow-up, and
by when?" (258), "This student did not pass — which earlier signal was
missed?" (230), "No extra educational support in place — has it been
offered?" (flagged students without support), "Second-period grade is below
pass — what changed?" (students with G2 < 10). The full per-student
questions are in `data/processed/at_risk.csv`.

## Recommendation

**Start with the 63 students with 2+ past failures and the 59 with G2 < 10
and 10+ absences** — the two smallest, highest-signal groups inside the 258
flagged — and work through the generated questions for each student before
deciding anything. Do not build an attendance crackdown on this data: the
linear relationship is zero, and the only defensible attendance action is
following up chronic absence (11+). Do not read the support numbers as
evidence about support: support goes to the weakest students by design.
And do not wait for the final grade — by the second period, the outcome is
largely visible in G2.

## Limitations (short form, all 9)

1. Two schools in one Portuguese city, 2005–2006 — a case study, not a
   general claim.
2. G3 = 0 for 53 students — all sat the first period, but 20 also scored
   0 in the second period. Fail rate 22.03% with them, 17.86% without.
3. Absences barely correlate linearly — no smooth-gradient claim.
4. Study time is self-reported in 4 coarse bands.
5. `schoolsup` goes to weaker students — selection, not treatment.
6. G2 is weeks before G3 — classifier is early-warning, not a forecast.
7. 366 distinct students in both subjects (382 merged rows) — combined
   figures are subject-records.
8. Grades are on the Portuguese 0–20 scale, pass at 10.
9. No causal identification — associations only, questions not prescriptions.

## Traceability

| Claim | Source file |
|---|---|
| 1,044 rows, 395 + 649, 662 unique, 366 distinct overlap (382 merged rows) | `students.csv`, `data_source.json` |
| Pass rates 67.09% / 84.59% / 77.97%; fail 22.03% | `students.csv` |
| Correlations (G1 0.81, G2 0.91, absences −0.05, studytime 0.16) | `correlations.csv` |
| Group means (studytime, failures, absence bands) | `summaries.csv` |
| ANOVA, Kruskal–Wallis, chi-square, OLS | `inference.csv` |
| Classifier metrics (2 models × 2 variants) | `classifier_metrics.csv` |
| At-risk 258 (140 / 118), risk factors, questions | `at_risk.csv` |
| SQL verification (pass rates, means, at-risk counts) | `students.sqlite` |
