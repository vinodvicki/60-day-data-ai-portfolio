# Day 43 — Methods and caveats

## The central caveat
Phishing (Nazario 2023–24, CC BY 4.0, hand-labelled, one inbox) vs
legitimate mail (SpamAssassin ham 2002–03, no licence, copyright with
senders, mostly mailing lists/newsletters). Era, source, HTML habits
(has_html 98.5% vs 6.0%) and vocabulary are confounded with the label.
Every metric is therefore a historical-corpus benchmark. It does not
estimate performance on a modern inbox, against LLM-written phishing,
or against brand impersonation without urgency language. Not a
production filter; text-only signals omit SPF/DKIM/DMARC, URL
reputation and attachment analysis.

## Leakage controls
Exact-duplicate removal (normalised subject+body hash) before
splitting; group-disjoint 60/20/20 split by subject-template +
sender-domain hash (2,947 groups, zero overlap asserted); TF-IDF and
scalers fit on train only; operating threshold chosen on validation
only (lowest threshold with FPR ≤ 1%); test evaluated once at the
frozen threshold. First training run ranked corpus-identity tokens
(mailbox owner/corpus hostnames) among the strongest coefficients;
`redact()` now scrubs them and a regression test asserts their
absence from committed extracts. Remaining artefacts (mailing-list
terms, HTML tokens) are disclosed in top_terms.csv, not hidden.

## Models and selection
Prevalence baseline (PR-AUC 0.210) and a transparent lexicon rule
(urgency/credential/money hits + URL/shouting signals, weights fixed
in code; test PR-AUC 0.523, recall 0.222 at its FPR-capped threshold)
precede ML. TF-IDF (word 1–2 grams, min_df 2, max 5,000 features,
sublinear) logistic regression (C=1, class_weight balanced) beat
TF-IDF+15 engineered features on validation PR-AUC (0.9896 vs 0.9878),
so the simpler model ships; engineered features are published for
analysis. Class weighting inflates scores — calibration ECE 0.100 on
test; scores are rankings, not probabilities.

## False-positive economics
Threshold choice is policy: at 0.470, ~11/1,000 legitimate quarantined
and ~21/1,000 phishing missed on this corpus; hard ham (newsletters)
FP rate 10.42% vs easy ham 0.20% shows pooled FPR hides the risk
slice. No dollar costs are invented; counts per 1,000 are the honest
unit. A real deployment needs an FP budget by sender class and a
quarantine-review path, not a single global threshold.

## Sensitivities
Temporal (train without 2024 phishing → test on it): PR-AUC 0.9928,
precision 0.940, recall 0.969, FPR 0.74%. Spam transfer (2003
SpamAssassin spam, never trained): only 25.5% flagged — the model
learned modern phishing style, not unwanted mail in general.

## Reproducibility
`python src/data_pipeline.py --offline` rebuilds all processed CSVs
byte-identically from committed redacted extracts. Dashboard scoring
replicates TF-IDF+logistic from committed coefficient tables (no
pickle). Dependencies pinned (Day 42 pins verbatim).
