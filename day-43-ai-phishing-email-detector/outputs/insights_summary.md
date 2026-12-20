# Day 43 insights — AI Phishing Email Detector

**Caveat first:** phishing 2023–24 (Nazario, CC BY 4.0) vs legitimate
2002–03 mail (SpamAssassin ham, no licence, copyright with senders).
Label is confounded with era/source; metrics are a historical
benchmark, not modern-inbox performance, and this is not a production
filter. Adversarial/LLM-written phishing is unmeasured.

1. Winner TF-IDF logistic regression (validation PR-AUC 0.9896 vs
   TF-IDF+engineered 0.9878; prevalence 0.210, lexicon test 0.523).
   Threshold 0.470 from validation FPR≤1% rule (validation FPR 0.92%).
   Test (685; 144 phishing): TP 141, FP 6, TN 535, FN 3 — precision
   0.959, recall 0.979, FPR 1.11%, PR-AUC 0.9977, ROC-AUC 0.9994,
   Brier 0.0208. ~11 legitimate quarantined and ~21 phishing missed
   per 1,000 of each at this threshold. At 0.50: P 0.966, R 0.979,
   FPR 0.92%.
2. FP concentration: hard ham 10.42% (5/48) vs easy ham 0.20% (1/493).
   Legitimate newsletters/product mail are the deployment risk.
   FN subjects are bland/evasive ("IMPORT & EXPORT PERMlT" ×2,
   soft-hyphen-obfuscated "Account will be disabled").
3. Calibration poor in absolute terms: ECE 0.100; score 0.1–0.2 →
   0/179 phishing, 0.7+ → 131/131. Ranking + threshold, not a
   probability, without recalibration on representative data.
4. Transfer: only 25.5% (120/470) of 2003 SpamAssassin spam flagged —
   modern-phishing style learned, not unwanted mail generally.
   Temporal 2023→2024: PR-AUC 0.9928, P 0.940, R 0.969, FPR 0.74%.
5. Artefacts disclosed: has_html 98.5% phishing vs 6.0% ham;
   credential hits 2.59 vs 0.28; top legitimate terms are list
   artefacts. Corpus-identity tokens caught in run 1 and scrubbed,
   with a regression test.

Next actions if this were real: representative modern legitimate mail,
recalibration, hard-ham-style FP budget per sender class, URL/header
authentication signals (SPF/DKIM/DMARC) — text alone is not a filter.
