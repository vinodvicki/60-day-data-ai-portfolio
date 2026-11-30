# Day 23 — AI-Powered Bug Report Classifier: Insights

**Data:** 680 labeled GitHub issues from 9 repos, fetched 2026-11-30
(GitHub REST API, unauthenticated, 45 core calls). **Final class set:**
bug (323) vs feature (46) — 369 training rows (295 train / 74 test,
stratified 80/20, seed 42). Dropped by the ≥25-example rule:
performance (13), documentation (13), question (6). 279 labeled issues
carry no category label and are excluded. Every number below is traceable
to `data/processed/issues.csv`, `metrics.csv`, `calibration.csv`,
`confusion_matrix.csv`, `predictions.csv`, and `data_source.json`.

## Headline metrics (held-out test set, 74 issues)

| Metric | Value |
|---|---|
| Accuracy | 0.919 |
| Macro-F1 (headline) | 0.790 |
| Bug — precision / recall / F1 (support 65) | 0.940 / 0.969 / 0.955 |
| Feature — precision / recall / F1 (support 9) | 0.714 / 0.556 / 0.625 |
| Confusion matrix (rows = true, cols = predicted) | bug→bug 63, bug→feature 2; feature→bug 4, feature→feature 5 |
| Max calibration gap (10 bins) | 0.228 — exceeds the 0.15 limitation threshold |
| Share of test predictions ≥0.80 confidence | 31.1% (23 of 74) |
| Share of test predictions <0.50 confidence | 0.0% (0 of 74) |
| 5-fold CV accuracy (training set) | 0.946 ± 0.013 — 2.7 points from test accuracy, no >10-point flag |
| Baselines (macro-F1) | Majority-class 0.468; MultinomialNB 0.656 — LogisticRegression (0.790) beats both |
| Team coverage | 55.3% (204 of 369 training issues carry an area label) |

## Finding 1 — The classifier is strong on bugs, weak on features

Bug F1 is 0.955 (precision 0.940, recall 0.969 on 65 test issues) while
feature F1 is only 0.625 (precision 0.714, recall 0.556 on 9 test issues).
The headline accuracy of 0.919 flatters the model — with bug at 87.8% of
the test set, accuracy barely punishes ignoring the minority class, which
is why macro-F1 (0.790) is the honest headline. The model still clears
both baselines by a wide margin (majority-class 0.468, MultinomialNB
0.656), and 5-fold CV (0.946 ± 0.013) agrees with the test result, so the
gap is a real class-imbalance effect, not a split artefact. See
`outputs/charts/04_per_class_performance.png`.

## Finding 2 — The confusion runs one way: features are mistaken for bugs

Of the 6 test errors, 4 are real feature requests predicted as bugs and
only 2 are bugs predicted as features (see
`outputs/charts/02_confusion_matrix.png`). Feature requests that read like
defect reports — "X is broken, please add Y" — are the model's blind spot,
and with only 46 feature examples against 323 bugs the model has little
chance to learn the distinction. The same thin-data story sits behind the
dropped classes: documentation (13), question (6) and performance (13)
examples exist in the pool but are too few to model at all under the
≥25-example rule, and next.js contributes 0 training rows. More labeled
examples would help the minority class first, not the majority.

## Finding 3 — Confidence is over-stated, not under-stated

The maximum calibration gap is 0.228, above the 0.15 limitation
threshold — a limitation, not a pass. In the 0.6–0.7 confidence bin the
model is right 88.9% of the time while claiming 66.1%, and in the 0.7–0.8
bin it is right 96.2% while claiming 75.0% (see
`outputs/charts/03_calibration.png`). The model is systematically more
accurate than its own confidence suggests, so a triager reading "66%
confident" is getting a more reliable prediction than the number implies.
No test prediction fell below 0.50 confidence, so the "uncertain — needs
human triage" flag never fired on the test set — but 31.1% of predictions
sit at ≥0.80 confidence, where the model was right on every test issue.
No recalibration was applied (out of scope for this day).

## Recommendation

Route every prediction below 0.50 confidence to a human triager — the
dashboard already flags these "uncertain — needs human triage" and shows
the top-2 classes — and prioritise collecting more labeled **feature**
examples before trusting the classifier on feature requests: feature
recall (0.556) is the binding constraint, and the class needs more
support before it improves. In parallel, gather documentation (13),
question (6) and performance (13) examples toward the 25-example bar so
those classes can be modelled at all; until then, do not present the
classifier as covering them.

## Limitations

- 2-class model only (bug vs feature); performance, documentation and
  question are reported, not modelled.
- Newest-5-pages sampling is a recency bias; next.js contributes 0
  training rows.
- Calibration gap 0.228 exceeds 0.15 — confidence scores are not
  well-calibrated; no recalibration applied.
- The team suggestion is a transparent label rule, not a model output;
  team coverage is 55.3% overall and 0% for react, tensorflow and nodejs.
- The rejected repo pytorch/pytorch is absent by design (brief §1.3: its
  sampled issues carry triage/module labels only, no verified category
  label). No repo was dropped by the <20-in-5-pages rule.
- Educational prototype, not a production triage system.
