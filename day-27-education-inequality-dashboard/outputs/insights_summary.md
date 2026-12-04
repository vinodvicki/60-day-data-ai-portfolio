# Day 27 — Education Inequality Dashboard: Insights

**Scope:** 6 states (CA, TX, NY, FL, MA, WY), school years 2015–2019,
**10,659 district-years** (2,364 districts) across **28 state-years**.
Two state-years are absent from the source: the portal returns 0
EDFacts grad-rate rows for TX 2019 and WY 2016, so the 2019 test year
excludes Texas (n = 1,369). Every number below is traceable to the
committed panel CSVs / `summaries.csv` / `inference.csv` /
`ols_results.csv` / `classifier_metrics.csv` / `fairness.csv` /
`equity_gaps.csv`. WY's post-filter state-year counts are 47 each —
above the rule-D2 threshold of 30, so no quintile-chart exclusion
applies. All associations are observational, not causal.

## Funding and graduation distributions

- Funding per pupil: median $13,386, mean $15,568, range $990–$201,845
  (the $201,845 maximum is a real published value for a tiny district;
  only 4 district-years exceed $60,000). By state (mean): NY $23,426,
  WY $19,267, MA $16,786, CA $12,819, TX $10,535, FL $9,604.
- Graduation rate (cohort-weighted): TX 91.0%, CA 88.5%, MA 87.8%,
  NY 86.9%, FL 85.4%, WY 81.5%. Panel median district rate 92.0%.
- Child poverty (SAIPE): Low 2,812 / Medium 4,251 / High 3,596
  district-years. Cohort-weighted graduation: Low 93.5%, Medium 88.6%,
  High 84.3%.

## Inference

- Pearson r, funding vs graduation: pooled **−0.17** (p < 0.001);
  within-state-year demeaned (headline) **−0.11** (p < 0.001),
  n = 10,659.
- OLS (cohort-weighted, HC1 SEs, state + year fixed effects):
  funding coefficient **−0.14 pp per $1,000** (95% CI −0.24 to −0.05,
  p = 0.003); poverty coefficient −0.43 pp per 1 pp of child poverty
  (p < 0.001); log-enrolment coefficient −1.17; R² = 0.41,
  adj R² = 0.41. Funding–poverty correlation r = −0.27.
- Q5–Q1 graduation gap: cohort-weighted −4.6 pp (Q1 91.0% → Q5 86.4%);
  district-mean difference −3.3 pp (95% CI −3.8 to −2.8, n = 4,267).
- High–Low poverty-band gap: district-mean difference −6.3 pp
  (95% CI −6.7 to −5.9, n = 6,408).
- Mean econ-disadvantaged gap (all minus econ-disadvantaged):
  **+4.3 pp** (95% CI 4.2–4.4, n = 7,082 district-years with a gap).
  Mean race gap (max–min across published race slices): **+8.5 pp**
  (95% CI 8.2–8.7, n = 4,171).

## Classification (test year 2019, n = 1,369)

| Model | Variant | Accuracy | Precision (high) | Recall (high) | F1 (high) | ROC-AUC |
|---|---|---|---|---|---|---|
| Logistic regression | full | 0.638 | 0.635 | 0.796 | 0.707 | 0.706 |
| Logistic regression | funding only | 0.543 | 0.546 | 0.975 | 0.700 | 0.529 |
| Decision tree (depth 3) | full | 0.680 | 0.719 | 0.682 | 0.700 | 0.726 |
| Decision tree (depth 3) | funding only | 0.560 | 0.568 | 0.812 | 0.668 | 0.546 |

The full variant adds ~0.18 AUC over funding alone for both models —
poverty, enrolment and revenue mix carry the signal, not funding.

## Fairness across poverty bands (test year 2019)

| Model / variant | Band | n | Observed high rate | Predicted-positive rate | Recall (high) |
|---|---|---|---|---|---|
| Log. reg. / full | Low | 554 | 0.753 | 0.984 | 0.988 |
| Log. reg. / full | Medium | 575 | 0.445 | 0.677 | 0.711 |
| Log. reg. / full | High | 240 | 0.317 | 0.017 | 0.026 |
| Dec. tree / full | Low | 554 | 0.753 | 0.866 | 0.902 |
| Dec. tree / full | Medium | 575 | 0.445 | 0.280 | 0.391 |
| Dec. tree / full | High | 240 | 0.317 | 0.292 | 0.461 |

- Logistic regression (full): demographic-parity difference **0.97**,
  equal-opportunity difference **0.96**. Decision tree (full): 0.59 /
  0.51. Funding-only variants: 0.03–0.12 (they predict almost
  everything high). These are descriptive disparities in the data and
  the model — they show where the classifier performs differently
  across poverty bands, not why, and are never proof of bias in a
  district or a state.

## Finding 1 — The funding–graduation association runs the "wrong" way

After poverty, enrolment, state and year are held fixed, each extra
$1,000 per pupil is associated with a **0.14 pp lower** graduation
rate (95% CI −0.24 to −0.05). The raw pattern is the same: the
best-funded quintile graduates 4.6 pp fewer students than the
worst-funded quintile (cohort-weighted). The cross-state contrast
drives it — New York spends the most ($23,426 mean) and graduates
86.9%, while Texas spends the least ($10,535) and graduates 91.0% —
and the within-state-year demeaned r (−0.11) shows the negative tilt
survives inside states too. This is observational: funding levels
reflect cost structures, student needs and state finance formulas,
none of which the model can separate. It refutes the simple story
that "more money per pupil = more graduates" in this panel; it does
not show that spending harms graduation.

## Finding 2 — Poverty is the gradient that matters

The poverty gradient dwarfs the funding gradient: Low-poverty
districts graduate 93.5% vs 84.3% for high-poverty districts (a 9.2 pp
cohort-weighted gap; −6.3 pp on district means), and the OLS poverty
coefficient (−0.43 pp per 1 pp of poverty) is three times the funding
coefficient in magnitude with a far tighter CI. Within districts, the
mean econ gap is +4.3 pp and the mean race gap +8.5 pp — the gaps
between student groups inside the same district are as large as the
gaps between rich and poor places. Any funding analysis that omits
poverty misattributes poverty's gradient to money.

## Finding 3 — Funding alone cannot classify graduation outcomes

Funding alone is barely better than chance at classifying
above-median graduation (AUC 0.53–0.55), while adding poverty,
enrolment and revenue mix lifts AUC to 0.71–0.73. But the full models
buy that accuracy by leaning hard on poverty: logistic regression
predicts high graduation for 98.4% of Low-poverty test districts and
only 1.7% of High-poverty ones (parity difference 0.97). A model that
uses poverty this aggressively will systematically under-predict
success in high-poverty places — exactly the districts an
early-warning tool would most need to get right.

## Recommendation

A state-level analyst should look first at the **high-poverty,
low-funding districts** — where the graduation gaps are widest and
where the classifier is least reliable — and treat the funding
numbers as a prompt to investigate *why* high-spending districts
graduate fewer students (student-need mix, cost of living, district
size and charter composition) rather than as evidence for or against
spending more. The next step is a within-state, need-adjusted
comparison (e.g. special-education and English-learner shares, which
this panel does not carry) before any funding conclusion is drawn.

## Limitations

- 6 states only; 2015–2019 only; TX 2019 and WY 2016 absent from the
  source, so 2019 excludes Texas.
- Observational, no causal identification; funding–poverty correlation
  r = −0.27.
- Suppressed small cohorts dropped; elementary-only districts have no
  graduation rate and are absent from the panel.
- Quintiles are relative within state-year; the classifier predicts a
  median-split label, not a real-world outcome; fairness gaps are
  descriptive.
- Per-state band pooling (rule D4): WY High (n = 13) and FL Low
  (n = 5) pooled over 5 years fall below 30 and are pooled with the
  adjacent band wherever a per-state band rate is reported.
- SAIPE poverty is returned by the API as a proportion (0–1) despite
  its `_pct` name; converted to percent in the pipeline.
