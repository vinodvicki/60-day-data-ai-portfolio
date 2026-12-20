# Day 43 — AI Phishing Email Detector

Can a transparent text classifier flag phishing e-mail while rarely
quarantining legitimate mail — and show *why* in terms a non-specialist
can audit? This is an email detector prototype plus evaluation summary,
built false-positive-first: the operating threshold is chosen on
validation to cap the false-positive rate, and every error is published.

**Read this first: this is not a production filter, and the headline
metrics are not modern-inbox performance.** Phishing mail is 2023–2024
(Nazario corpus); legitimate mail is 2002–2003 (SpamAssassin ham). The
label is therefore confounded with era and source — HTML habits, list
footers, vocabulary drift — so a near-perfect score here partly means
"learned to tell 2024 phishing from 2003 mailing lists". The honest
findings are where it breaks: hard ham, calibration, and transfer to
same-era spam (below). Adversarial drift — LLM-written phishing,
brand impersonation with no urgency words — is unmeasured.

![Dashboard](screenshots/dashboard.png)

## Data (all real, `synthetic: false`, fetched 2026-12-20)

- **Phishing (718 kept):** Jose Nazario phishing corpus,
  `phishing-2023` (419 parsed, 369 kept) + `phishing-2024` (403 parsed
  incl. 1 folder-internal placeholder, 351 kept; 2 further global
  duplicates removed). **Licence CC BY 4.0**, verified in the source
  `README.txt`/`LICENSE.txt`; attribution: Jose Nazario.
  Hand-classified, one person's inbox — representative, not exhaustive,
  may contain label errors.
- **Legitimate (2,704 kept):** SpamAssassin public corpus
  `easy_ham` (2,500 parsed, 2,464 kept) + `hard_ham` (250 parsed, 240
  kept; ham that looks spammish — the false-positive stress set).
  **No licence is granted** for this corpus; copyright remains with the
  original senders (corpus `readme.html`). No CC claim is made. It is
  offered for spam-filter testing — never send it into a live system.
- **Transfer check only (470 kept):** SpamAssassin `spam` (500 parsed),
  never trained on.
- Committed extracts are redacted (URLs/e-mail addresses/long digit
  runs → tokens; corpus-identity artefacts scrubbed — see Methods),
  truncated (subject ≤160, body ≤1,200 chars), recipient headers
  dropped, sender domain stored only as a SHA-256 prefix. Raw
  downloads (~26 MB) are git-ignored cache, not committed. Provenance:
  [`data/data_source.json`](data/data_source.json),
  [`data/README.md`](data/README.md).

## Headline findings

1. **At the frozen operating threshold, test precision 0.959, recall
   0.979, FPR 1.11% — but read the caveat above before quoting it.**
   Winner by pre-registered validation PR-AUC: TF-IDF (word 1–2 grams)
   logistic regression (validation PR-AUC 0.9896 vs TF-IDF+engineered
   0.9878). Threshold 0.470 chosen on validation only (lowest with
   validation FPR ≤ 1%; validation FPR 0.92%, 5 FP). On held-out test
   (685 messages, 144 phishing): TP 141, FP 6, TN 535, FN 3;
   PR-AUC 0.9977, ROC-AUC 0.9994, Brier 0.0208. Per 1,000 legitimate
   messages that is ~11 quarantined; per 1,000 phishing, ~21 missed.
   At threshold 0.50: precision 0.966, recall 0.979, FPR 0.92% (5 FP).
2. **False positives concentrate exactly where they should worry you:
   hard ham.** Easy-ham FPR 0.20% (1/493) vs hard-ham FPR 10.42%
   (5/48) — legitimate newsletters/product mail (Netscape, CNET,
   horoscope, headlines) look like phishing to a text model. Any real
   deployment lives or dies on this slice, not the pooled FPR.
3. **Baselines show the ML is doing real work — and the lexicon is not
   enough.** Prevalence baseline PR-AUC 0.210. Transparent urgency/
   credential lexicon rule: test PR-AUC 0.523; at its own
   validation-FPR-capped threshold, precision 0.865 but recall only
   0.222 (112 of 144 phishing missed). Keyword lists catch the loud
   phishing and miss the rest.
4. **Scores are poorly calibrated in absolute terms (ECE 0.100).**
   Class-weighted training inflates scores: messages scored 0.1–0.2
   were phishing 0.0% of the time (0/179), 0.2–0.4 also 0.0% (0/30),
   while 0.7+ was 100% (131/131). Treat the score as a ranking with a
   threshold, not a probability, unless recalibrated on representative
   data. Brier 0.0208 still beats prevalence (0.166) and lexicon
   (0.244) because ranking is strong.
5. **Transfer exposes the era artefact.** The frozen model flags only
   25.5% (120/470) of same-era (2003) SpamAssassin spam — it learned
   modern phishing style, not "unwanted mail" in general. Temporal
   sensitivity is kinder: training without 2024 phishing and testing
   on it gives PR-AUC 0.9928, precision 0.940, recall 0.969, FPR
   0.74% (n=606) — one year of drift within the same corpus is
   survivable; twenty years and a different mail population is the
   untested leap. Engineered features underline the confound:
   has_html 98.5% of phishing vs 6.0% of ham; credential-lexicon hits
   2.59 vs 0.28 per message; urgency hits 1.74 vs 0.40.

## Charts

![PR and ROC curves](outputs/charts/01_pr_roc_curves.png)

![Threshold tradeoff](outputs/charts/02_threshold_tradeoff.png)

![Calibration](outputs/charts/03_calibration.png)

![Top coefficients](outputs/charts/04_top_coefficients.png)

![Subgroup error rates](outputs/charts/05_subgroup_error_rates.png)

## Methods in brief

- **Leakage discipline:** exact-duplicate removal on normalised
  subject+body (50+51 phishing, 36+10 ham, 30 spam duplicates dropped,
  +2 global); group split 60/20/20 (train 2,052 / validation 685 /
  test 685) by subject-template + sender-domain group (2,947 groups,
  asserted zero overlap) so campaign templates cannot straddle splits;
  TF-IDF/scalers fit on train only; threshold on validation only; test
  touched once. Corpus-identity tokens (mailbox-owner/corpus names)
  were caught among the top coefficients in the first run and are now
  scrubbed in `redact()` — a regression test keeps them out.
- **Models:** prevalence and lexicon baselines first; TF-IDF logistic
  regression vs TF-IDF + 15 engineered features, winner by validation
  PR-AUC (pre-registered; engineered features did not win and are not
  in the shipped scorer, but are published in `feature_summary.csv`).
- **Explanations are exact:** per-token contribution = coefficient ×
  TF-IDF value. Top phishing terms: `your`, `account`, `numtoken`,
  `email`, `please`, `password`, `dear`; top legitimate terms are
  mailing-list artefacts (`urltoken date`, `url`, `list`, `wrote`) —
  visible era leakage, disclosed rather than hidden. Explanations
  explain the model, not attacker intent.
- **Prototype:** Streamlit app scores pasted subject/body from
  committed CSV tables (vocabulary/idf/coefficients — no pickle),
  shows verdict vs threshold and token contributions. Never paste
  real credentials or private mail into any demo.

Full detail: [`docs/methods_and_caveats.md`](docs/methods_and_caveats.md),
[`outputs/insights_summary.md`](outputs/insights_summary.md),
[`notebooks/analysis.ipynb`](notebooks/analysis.ipynb).

## Run it

```bash
pip install -r requirements.txt
python src/data_pipeline.py --offline   # rebuild processed CSVs, no network
python src/make_charts.py
streamlit run src/app.py                # prototype dashboard
pytest --cov=src                        # tests + coverage
```

Quality gates: black + ruff clean, mypy clean (13 files), pytest 29/29
with coverage 78.65%, notebook executed with 0 errors, offline rebuild
byte-identical, Streamlit smoke HTTP 200 + health check with real
screenshot, orchestrator validate 11/11. Licence: MIT for code
([`LICENSE`](LICENSE)); data licences as above.
