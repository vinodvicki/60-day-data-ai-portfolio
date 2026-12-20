# Day 43 — Plan (Stage 2 Planner, 2026-12-20)

Source of truth for Stages 3–6. Endpoints/licences/definitions copied
from `research_brief.md` (verified 2026-12-20), never re-searched.
Roadmap: DAY 43 AI Phishing Email Detector — classify text as
phishing/legitimate, false-positive focus, clear explanations;
deliverable: detector prototype + evaluation summary. Sector:
Cybersecurity.

## 1. Problem and audience
Can a transparent text classifier flag phishing e-mail while rarely
quarantining legitimate mail — and can it show *why* in terms a
non-specialist can audit? Audience: security-aware practitioners and
small-team IT/front-desk leads evaluating whether a lightweight filter
is trustworthy. **This is a prototype evaluated on historical public
corpora, not a production filter** (era/source confound, §3.3).

## 2. Questions
1. At a validation-chosen operating threshold targeting FPR ≤ 1%, what
   precision/recall/FPR does the frozen model achieve on held-out test,
   vs prevalence and lexicon baselines?
2. Where do false positives concentrate (easy_ham vs hard_ham) and what
   do FP/FN errors look like (redacted examples, feature profile)?
3. Are scores calibrated, which tokens/features drive decisions, and
   how much degrades under 2023→2024 temporal shift and on same-era
   spam transfer?

## 3. Data (frozen)
### 3.1 Phishing — Nazario corpus (CC BY 4.0, attrib. Jose Nazario)
`phishing-2023` + `phishing-2024` mboxes from
`https://monkey.org/~jose/phishing/`. Drop folder-internal
placeholder, empty-body and exact-duplicate messages (counted).
### 3.2 Legitimate — SpamAssassin ham (no licence; copyright senders)
`20030228_easy_ham.tar.bz2` (2,500) + `20030228_hard_ham.tar.bz2`
(250) from `https://spamassassin.apache.org/old/publiccorpus/`.
`20030228_spam.tar.bz2` (500) = transfer check only, never trained.
### 3.3 Caveats front and centre
Ham 2002–03 vs phishing 2023–24: label is confounded with era/source;
metrics are an upper-bound-style historical benchmark, not modern
inbox performance. Hand-labelled phishing may contain errors.
Adversarial drift (LLM-written phishing, brand impersonation without
urgency lexicon) is unmeasured. FP cost is real (lost legitimate
mail); threshold choice is a policy decision, not a constant.
### 3.4 Committed extracts
Redact URLs→`urltoken`, e-mail addresses→`emailtoken`, long digit
runs→`numtoken`; drop recipient headers; keep subject (redacted,
≤160 chars) + body text (redacted, whitespace-collapsed, ≤1,200
chars), sender-domain SHA-256 prefix (grouping only), source, year.
Files: `data/raw/nazario_phishing_extract.csv`,
`data/raw/spamassassin_ham_extract.csv`,
`data/raw/spamassassin_spam_extract.csv` — each <1 MB (split ham if
needed), total committed data <5 MB. Raw mbox/tar downloads are
`data/raw/cache_*` (git-ignored, deleted before validate).
`data/data_source.json`: URLs, fetch date, SHA-256 of downloads,
counts at each cleaning step, licences verbatim, `synthetic: false`.

## 4. Methods (pre-registered)
- Dedupe: normalised (lowercase, digits/punct stripped) subject+body
  SHA-256; keep first, count removals per source.
- Group: normalised subject template + sender-domain hash. Split
  60/20/20 train/validation/test, stratified by label, group-disjoint
  (assert zero group overlap; report group counts). Seed 42.
- Text: subject + body. TF-IDF word 1–2 grams, min_df=2,
  max_features=5,000, sublinear_tf, fit on train only.
- Engineered features (own code): log length, word count, URL count,
  email-token count, digit ratio, caps ratio, exclamation/question
  counts, HTML presence, urgency-lexicon hits, credential-lexicon
  hits, money-lexicon hits, subject caps/exclamation, has_attachment
  header flag where present. Standardised on train.
- Baselines: prevalence-only; lexicon rule score (transparent weights
  in code) with its own validation threshold by the same FPR rule.
- Models: (A) TF-IDF + LogisticRegression(C=1.0, class_weight=
  balanced, max_iter=1000); (B) TF-IDF + engineered + same LR.
  Winner by validation PR-AUC; tie → simpler model A.
- Threshold: lowest validation threshold with FPR ≤ 1.0%; frozen for
  test. Also report 0.50. Calibration: 10 equal-width bins on test,
  Brier, ECE. Subgroups: easy vs hard ham FPR; phishing by year
  recall. Sensitivities: train phishing-2023-only → test phishing-2024
  (+ same ham test); frozen model scored on SpamAssassin spam.
- Explainability: top-25 positive/negative coefficients; per-message
  token contributions (coef × tf-idf) in dashboard + error table.
- Hand-validation: one metric recomputed by independent arithmetic
  from committed predictions CSV (tester).

## 5. File tree (exact)
```
day-43-ai-phishing-email-detector/
├── README.md requirements.txt .gitignore LICENSE pyproject.toml
├── .pre-commit-config.yaml research_brief.md plan.md test_report.md
├── checkpoint-stage{1..5}-*.md publisher_handoff.md
├── data/{README.md,data_source.json,raw/*.csv,processed/*.csv}
├── docs/methods_and_caveats.md
├── notebooks/analysis.ipynb
├── outputs/{insights_summary.md,charts/01..05_*.png}
├── screenshots/dashboard.png
├── src/{__init__.py,features.py,model.py,data_pipeline.py,
│        make_charts.py,app.py,requirements.txt}
└── tests/{conftest.py,test_features.py,test_model.py,
           test_pipeline.py,test_offline.py,test_make_charts.py,
           test_smoke.py}
```
Processed CSVs: `split_assignments.csv`, `model_metrics.csv`,
`threshold_sweep.csv`, `calibration_bins.csv`,
`test_predictions.csv`, `validation_predictions.csv`,
`subgroup_metrics.csv`, `error_cases.csv`, `top_terms.csv`,
`model_vocab.csv` (term,idf,coefficient — dashboard scoring without
pickle), `engineered_model.csv`, `feature_summary.csv`,
`sensitivity_metrics.csv`.
Charts (5): 01 PR+ROC curves; 02 threshold tradeoff
(precision/recall/FPR vs threshold, operating point marked);
03 calibration; 04 top coefficients; 05 subgroup error rates
(hard vs easy ham FPR, phishing-year recall) with counts.
Dashboard: paste-an-email prototype (score, threshold verdict, token
explanations, engineered features) + evaluation summary from
committed CSVs; caveat banner; no network, no pickle.

## 6. Gates
Venv pinned (Day 42 pins verbatim); black+ruff clean; mypy clean from
inside day folder; pytest + coverage (single final figure pinned
everywhere); notebook nbconvert 0 errors (root resolved from notebook
location); offline rebuild byte-identical; Streamlit smoke fresh port
≥8502 HTTP 200 + `/_stcore/health`, real screenshot, port freed;
5 charts legible/to scale; orchestrator `--day 43 validate` 11/11;
frozen-tree check; data caps <1 MB/file, <5 MB total.

## 7. Root updates (optimizer/publisher staging)
Root README: Day 43 row Done (2026-12-20), planned 44–60, headline
paragraph after Day 42. CHANGELOG: `## 2026-12-20 — Day 43` above
Day 42, all prior preserved. Parent diffs vs live before push;
expected head 03e9c1c (Day 42 final; full SHA to verify live).

## 8. Success checklist
- [x] Real data only, licences exact (Nazario CC BY 4.0; ham no licence)
- [x] Group-disjoint split asserted; dedupe counted; test touched once
- [x] Baselines vs models; winner by validation PR-AUC
- [x] Operating threshold from validation FPR≤1% rule; test P/R/FPR
- [x] Calibration + subgroup FP analysis + error cases published
- [x] Temporal + spam-transfer sensitivities published
- [x] Explanations exact (coef×tf-idf); dashboard prototype works
- [x] All §6 gates green; one coverage figure everywhere
- [x] Caveats front and centre in README/insights/app
