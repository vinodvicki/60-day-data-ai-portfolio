# Day 43 — AI Phishing Email Detector: Research Brief (Stage 1, 2026-12-20)

Roadmap entry (verbatim, PDF p.7): **DAY 43 | AI Phishing Email Detector**
— "Problem / analysis: Classify text as phishing/legitimate with a focus
on false positives and clear explanations. GitHub deliverable: Email
detector prototype and evaluation summary." Phase: Cybersecurity
(Days 43–45; core skills classification, unsupervised learning, NLP,
explainability; suggested data: open phishing corpora).

## 1. Sources verified from scratch (2026-12-20, no key, no account)

### 1.1 Phishing (positive class) — Nazario phishing corpus, CC BY 4.0
- Index: `https://monkey.org/~jose/phishing/` (HTTP 200). Files used:
  `phishing-2023` (7.5 MB, 419 messages by mbox parse) and
  `phishing-2024` (15 MB, 403 messages incl. 1 mbox folder-internal
  placeholder). SHA-256 recorded in `data/data_source.json` at fetch.
- Licence verified at source, not assumed: `README.txt` states "The
  license for these files is CC-BY-4.0, enabling derivative works and
  commercial use but does require attribution"; `LICENSE.txt` is the
  full CC BY 4.0 text. Attribution: Jose Nazario.
- Caveats from the same README: hand-classified (may contain errors),
  representative not exhaustive (one person's inbox), earlier mailboxes
  anonymised but later ones are not, should not contain malware
  attachments. Consequence: we never commit raw mboxes; committed
  extracts are redacted (URLs/e-mail addresses/long digit runs replaced)
  and truncated, and recipient-identifying headers are dropped.

### 1.2 Legitimate (negative class) — SpamAssassin public corpus ham
- Index: `https://spamassassin.apache.org/old/publiccorpus/`
  (HTTP 200). Files used: `20030228_easy_ham.tar.bz2` (2,500 messages
  + directory entries) and `20030228_hard_ham.tar.bz2` (250; ham that
  looks spammish — HTML, coloured text — i.e. the false-positive stress
  set). `20030228_spam.tar.bz2` (500) is fetched only as an external
  transfer check, never trained on.
- Licence, stated exactly: **no licence is granted.** `readme.html`
  says messages were posted to public fora / sent knowing they may be
  made public / newsletters, and "Copyright for the text in the
  messages remains with the original senders." It is offered as a
  service to spam-filter developers, with the warning never to send
  the mail into a live system. We therefore make **no CC claim** for
  ham, attribute the corpus, and commit only short redacted truncated
  extracts needed to reproduce the metrics — not the corpus itself.
- Era warning: ham is 2002–2003 mailing-list/newsletter mail; phishing
  is 2023–2024. Source/era artefacts (list footers, HTML habits,
  vocabulary drift) are confounded with the label. This is the central
  limitation, carried front-and-centre everywhere, and probed with a
  hard_ham false-positive slice, a 2023→2024 temporal sensitivity, and
  a same-era spam transfer check. Results are **not** an estimate of
  performance on a modern inbox.

### 1.3 Rejected / not used, with evidence
- Kaggle "Phishing Email Dataset" (Enron/Ling/CEAS/Nazario/Nigerian/
  SpamAssassin composite, CC BY-SA 4.0 claimed by uploader): needs a
  Kaggle account/download auth, and the composite licence cannot
  override the underlying corpora's terms (SpamAssassin ham has none).
  Rejected: provenance/licence laundering risk.
- UCI SMS Spam Collection (id 228, CC BY 4.0 verified on UCI page):
  clean licence but SMS, not e-mail; kept as documented fallback only.
- UCI Spambase / Phishing Websites: precomputed features, no text —
  cannot meet the roadmap's text + explanation requirement.
- Enron / Ling / CEAS / TREC: legitimate-mail corpora with murky or
  research-only redistribution terms; not needed given 1.2.
- No synthetic data: real labelled corpora were usable, so the
  synthetic fallback (seed 42) is not invoked. `synthetic: false`.

## 2. Metric definitions (false-positive first)
- Positive = phishing. Precision, recall (TPR), FPR = FP/(FP+TN),
  F1, PR-AUC (primary ranking metric; prevalence ~23% makes ROC-AUC
  optimistic), ROC-AUC, Brier score, calibration bins + ECE.
- Operating threshold: chosen **on validation only** as the lowest
  threshold with validation FPR ≤ 1.0% (pre-registered rule; if none,
  the threshold minimising FPR then maximising recall). Test metrics
  are reported once at that frozen threshold. A 0.50 threshold is also
  reported for comparison, never tuned on test.
- Cost framing: FP cost (legitimate mail quarantined/lost trust) vs FN
  cost (credential theft) reported as counts per 1,000 legitimate and
  per 1,000 phishing messages at the operating point; no invented
  dollar costs.
- Leakage discipline: exact-duplicate removal on normalised
  subject+body hash before splitting; group split by template group
  (normalised subject with digits/punctuation stripped + sender-domain
  hash) so near-identical campaign templates cannot straddle
  train/validation/test; TF-IDF vocabulary/idf and scalers fit on
  train only; threshold on validation only; test touched once.
- Baselines before ML: (a) prevalence-only, (b) transparent lexicon
  rule score (own urgency/credential/money lexicon + URL/HTML signals).
  Models: TF-IDF (word 1–2 grams) logistic regression, and TF-IDF +
  engineered features logistic regression. Winner by validation PR-AUC
  (pre-registered), then frozen.

## 3. Explainability
Logistic coefficients × TF-IDF value per token (exact linear
contributions, no post-hoc surrogate); top positive/negative terms
published; dashboard shows per-message contributing tokens and
engineered-feature values. Explanations explain the model, not the
attacker's intent — stated in the app.

## 4. Size / reproducibility
Raw downloads (mbox/tar, ~26 MB total) are git-ignored cache
(`data/raw/cache_*`, removed before validate if needed); committed
redacted extracts each <1 MB, committed data <5 MB total.
`python src/data_pipeline.py --offline` rebuilds every processed CSV
byte-identically from the committed extracts with no network.
Dependencies: Day 42 pins verbatim, no new dependency.
