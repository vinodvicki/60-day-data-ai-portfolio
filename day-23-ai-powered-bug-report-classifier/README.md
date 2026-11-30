# Day 23 — AI-Powered Bug Report Classifier

> **60-Day Data Analytics + AI Portfolio, Day 23.**
> A simple ticket classifier with confidence scores, trained on real labeled
> GitHub issues from nine flagship open-source projects.

## Problem

Every large open-source project receives a stream of new issue tickets that a
human triager must read, categorise, and route to the right team. The labels
that make that routing fast already exist on past tickets — but only as
per-repo taxonomies (`bug` in one repo, `C-bug` in another, `kind/bug` in a
third), and only on a fraction of new arrivals. A new reporter typing a title
and body gets no guidance at all. This project answers: given a new issue's
title and body, what kind of issue is it — bug or feature — and how confident
is the classifier? Which team should own it (suggested transparently from the
issue's area labels, not presented as a model output)? And how much can a
triager trust the confidence scores?

## Dataset

- **Source:** GitHub REST API (`https://api.github.com`), fetched 2026-11-30,
  unauthenticated. 9 repos: vercel/next.js, rust-lang/rust,
  kubernetes/kubernetes, pandas-dev/pandas, react/react,
  microsoft/TypeScript, microsoft/vscode, tensorflow/tensorflow,
  nodejs/node. Fetch budget: `GET /repos/{repo}/issues?state=all&
  per_page=100&page=1..5` — 45 core calls, 5 pages per repo, stop-early at
  120 labeled issues per repo (never hit), drop rule <20 labeled in 5 pages
  (no repo dropped).
- **Pool:** 680 labeled issues kept (4,500 items fetched; 3,820 dropped as
  pull requests or unlabeled). Bodies trimmed to 2,000 chars at fetch time;
  only 11 fields kept per issue. Full provenance in
  [`data/README.md`](data/README.md).
- **Final class set (decided only by the ≥25-example rule at build time):**
  **bug (323) vs feature (46)** — 369 training rows. Dropped:
  performance (13), documentation (13), question (6). 279 labeled issues
  carry no category label and are excluded from training. The original ≥50
  rule would have left a 1-class model that cannot train; the plan was
  amended 2026-11-30 (threshold 50 → 25, plus TypeScript's genuine
  feature-request label `Suggestion` → feature, exact match only) — see
  `plan.md` §12 item 6.
- **Split:** stratified 80/20 by category, seed 42 (295 train / 74 test).
- **Attribution:** Data: GitHub REST API (https://api.github.com), fetched
  2026-11-30. Issue text © the respective project owners and reporters;
  GitHub and the GitHub logo are trademarks of GitHub, Inc.

## Tools

Python 3.12.3; pandas 3.1.1, numpy 2.5.5, matplotlib 3.11.2,
scikit-learn 1.9.1, scipy 1.18.1, streamlit 1.67.0, requests 2.34.2,
pytest 9.2.0, pytest-cov 7.1.0, jupyter 1.1.1, nbformat 5.11.1 (all pinned
in `requirements.txt`).

## Method

1. Fetch the 9 repos' newest issues (`src/data_pipeline.py --live`),
   drop pull requests and unlabeled issues, trim bodies, cache one JSON
   per repo in `data/raw/`.
2. Map labels to categories with the plan §3.1 rule (priority
   bug > performance > feature > documentation > question; first match
   wins), drop classes under 25 examples, and suggest an owning team from
   area labels with a transparent rule (never a model output).
3. Train one model: TF-IDF vectorizer (word n-grams 1–2, `max_features=5000`,
   `sublinear_tf=True`, English stop words) + LogisticRegression
   (multinomial, `C=1.0`, `max_iter=1000`, `class_weight="balanced"`).
   Confidence is the predicted class's `predict_proba`; below 0.50 the
   dashboard flags the prediction "uncertain — needs human triage" and
   still shows the top-2 classes.
4. Evaluate on the held-out test set (accuracy, per-class
   precision/recall/F1, macro-F1, confusion matrix), run the 10-bin
   calibration check, and compare against majority-class and
   MultinomialNB baselines plus 5-fold stratified cross-validation
   (notebook only). No serialized model file is committed — the app and
   notebook retrain in-memory from `data/processed/issues.csv`.

## Key insights

- **Headline metrics (held-out test set, 74 issues): accuracy 0.919,
  macro-F1 0.790.** LogisticRegression beats both baselines on macro-F1
  (majority-class 0.468, MultinomialNB 0.656). 5-fold CV accuracy
  0.946 ± 0.013, within 2.7 points of test accuracy — no stability flag.
- **Strong on bugs, weak on features.** Bug F1 0.955 (precision 0.940,
  recall 0.969, n=65); feature F1 0.625 (precision 0.714, recall 0.556,
  n=9). Of the 6 test errors, 4 are real feature requests predicted as
  bugs — feature requests that read like defect reports are the blind spot.
- **Confidence is over-stated, not under-stated.** Maximum calibration gap
  0.228, above the 0.15 limitation threshold: in the 0.6–0.7 confidence bin
  the model is right 88.9% of the time while claiming 66.1%. No test
  prediction fell below 0.50 confidence, so the "uncertain" flag never
  fired on the test set. 31.1% of test predictions sit at ≥0.80 confidence.
- **Team coverage is 55.3%** (204 of 369 training issues carry an area
  label). Most common suggested teams: TypeScript Core (44), TensorFlow
  Core (41), Compiler Team (32). Coverage is 0% for react, tensorflow and
  nodejs, where no area label matched the plan's area sets.
- Full brief with 3 findings + 1 recommendation:
  [`outputs/insights_summary.md`](outputs/insights_summary.md).

## Visuals

![Class distribution](outputs/charts/01_class_distribution.png)

![Confusion matrix](outputs/charts/02_confusion_matrix.png)

![Calibration](outputs/charts/03_calibration.png)

![Per-class performance](outputs/charts/04_per_class_performance.png)

![Dashboard](screenshots/dashboard.png)

## How to run

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Rebuild the processed data from the committed raw cache (no network):
python -m src.data_pipeline --offline

# Re-fetch live from the GitHub API (needs core quota >= 45):
python -m src.data_pipeline --live

# Draw the charts:
python -m src.make_charts

# Run the tests (coverage threshold 30):
pytest --cov=src --cov-fail-under=30 -q

# Run the dashboard:
streamlit run src/app.py
```

## Limitations

- **2-class model only.** Performance (13), documentation (13) and
  question (6) examples were too few to model under the ≥25-example rule;
  the classifier only distinguishes bug from feature.
- **Recency bias.** Training rows come from the newest 5 pages of issues
  per repo. Next.js contributes 0 training rows — all 47 of its labeled
  issues are performance or carry no category label.
- **Calibration gap 0.228 exceeds 0.15** — confidence scores are not
  well-calibrated; no recalibration was applied (out of scope for this day).
- **Labels are per-repo taxonomies** with no universal "bug" label; the
  category mapping is a per-repo rule applied identically at train and
  predict time. The issues list mixes PRs and issues (PRs are dropped
  before any metric).
- **"Owning team" is a documented label heuristic**, not a lookup and not
  a model output; team coverage is 55.3% overall.
- This is an educational analytics prototype, not a production triage
  system: every prediction below 0.50 confidence is flagged
  "uncertain — needs human triage".

## License

MIT — see [LICENSE](LICENSE). Copyright (c) 2026 Victor.
