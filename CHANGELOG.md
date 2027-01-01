# Changelog

All notable changes to the 60-Day Data Analytics + AI Portfolio, newest
first. Days are published one at a time to `main`; there are no versioned
releases.

## Unreleased

### Added (best-practice retrofit, 2026-11-18)

- CI now runs `agents/orchestrator.py --day N validate` for every changed
  day (secret scan, pinned-deps check, data-size rule, screenshot check).
- Test-coverage gate: `pytest-cov` with `--cov=src --cov-report=term-missing`
  and a `--cov-fail-under` threshold set at the measured floor across the
  12 published days (see "Coverage" below).
- Type checking: `mypy` (gradual) in CI and in the per-day `pyproject.toml`;
  new days are strict-by-default.
- Dependabot: weekly pip updates for the root dev requirements and every
  day's `requirements.txt` (`.github/dependabot.yml`).
- Pre-commit hooks (ruff, black, secret scan) via `.pre-commit-config.yaml`.
- `SECURITY.md`, `CONTRIBUTING.md`, `CHANGELOG.md`, `.editorconfig`,
  `.python-version` (3.12), issue templates and a pull-request template.
- README badges (CI status, MIT licence, Python 3.12).

### Coverage

Measured 2026-11-18 across the 12 published days (pytest-cov, `--cov=src`,
run from inside each day folder):

| Day | Coverage |
| --- | --- |
| 01 — Crypto Market Intelligence Dashboard | 48% |
| 02 — Crypto Risk & Volatility Analyzer | 42% |
| 03 — Crypto Market Anomaly Detector | 53% |
| 04 — YouTube Video Performance Analyzer | 43% |
| 05 — Social Media Sentiment Analyzer | 39% |
| 06 — Viral Content Trend Explorer | 38% |
| 07 — Disease Prevalence Dashboard | 45% |
| 08 — Hospital Readmission Risk Model | 35% |
| 09 — Healthcare Resource Demand Forecast | 43% |
| 10 — Retail Sales Intelligence Dashboard | 41% |
| 11 — Inventory Demand Forecast | 63% |
| 12 — Customer Segmentation Engine | 69% |

The `--cov-fail-under` threshold is set at the measured floor (the lowest
day), rounded down to the nearest 5 — currently **30**, since the lowest
day (Day 08) measures 34.94% in a clean sequential run under the exact CI
invocation (42 passed; 35% would fail it). It rises as coverage improves; the
threshold is a floor, not a target. Streamlit `app.py` files are the
largest uncovered share (they are exercised by the smoke test, not by
pytest).

## 2027-01-01 — Day 55: Data Analyst Job Market Intelligence

- Jobicy public Jobs API snapshot (`GET https://jobicy.com/api/jobs`
  `?count=100&industry=data-science`, "Data Science & Analytics",
  API v2.4.1, 1 page), retrieved 2027-01-01T14:32:02Z, postings
  published 2026-12-25T20:21:08Z–2027-01-01T06:17:18Z (Christmas–
  New Year week). Job listings data: Jobicy (https://jobicy.com)
  via its public Jobs API (https://jobicy.com/jobs-rss-feed).
  Listings are a dated historical snapshot and may be expired —
  check Jobicy for current status. Terms expressly permit storing,
  caching, processing, redistributing and AI-analysing listings to
  extract skills, with Jobicy credited and per-listing links to the
  original Jobicy URL; listings are not presented as own postings.
  Raw snapshot JSON 670,245 B, SHA-256
  `4ba1f442c90fb22ad4031ccf74f7cb129d4d4b219fe395fcd6618340e5022639`
  pinned in `data/data_source.json`, gitignored by exact path
  `data/raw/jobicy_snapshot.json` (project choice, not a licence
  restriction; no description text committed), `synthetic: false`.
  Committed data: frozen 30-skill `data/lexicon.csv` + illustrative
  `data/reference_profile.csv` inputs, 9 processed tables
  (minimal posting extract, posting×skill long table, role/skill/
  co-occurrence/geo/salary/gap/data-quality), `data/README.md` and
  `data/data_source.json`; every committed data file <1 MB.
- Funnel 72 at every stage: S0 raw 72 → S1 unique `id` 72 (0
  duplicates dropped, 0 duplicate title+company pairs) → S2
  analysis universe 72 (0 missing title/description) → S3 skill
  denominator 72 (0 descriptions <200 chars). Roles by title only
  (priority regex, management guard): Other data role 33, Data
  Engineer 11, Data Scientist 10, Other Analyst 7, ML/AI Engineer
  6, Data Analyst 4, Analytics Engineer 1, BI Analyst 0. Analyst
  family n=11 (DA 4 + BI 0 + Other Analyst 7) is the headline
  scope; DA-only figures are counts + Wilson intervals only, BI/AE
  reported as not measurable this week, never padded by widening
  the universe. 5 titles matched multiple role patterns
  (auditable in `postings.csv`).
- Skills from HTML-stripped description only (never title, to
  avoid circularity) with the frozen 30-skill lexicon v1 committed
  as data before the fetch; mention ≠ requirement/preferred/
  boilerplate. Universe SQL 50/72, Python 49/72; Analyst family
  Dashboards & reporting and SQL 9/11 each, Python 3/11; Data
  Scientist Python/SQL 10/10, Machine learning 7/10. Exactly 3
  role differences clear both-n≥10 + non-overlapping Wilson 95%
  intervals (Dashboards family-higher; Python, Machine learning
  DS-higher); all other skills indistinguishable at this n,
  including SQL and Statistics. No p-values. Hand-validated R
  defect kept, not retuned: universe R 4/72 = 1 true hit + 3
  "with R&D" false positives; Analyst-family R 0/11 unaffected.
- Geography is applicant eligibility (`jobGeo`, multi-label,
  shares can sum >100%), not employer location: eligible in USA
  36/72, UK 12/72, Canada 7/72. Senior+Director 51/72,
  Entry-Level/Junior 2/72; Full-Time 59, Contract 11, Internship
  2 — senior, remote, holiday-week, one-board demand; entry-level
  and whole-market inference not supported, absence ≠ closed.
- Salary disclosed 38/72, all complete (0 invalid); currency×period
  USD yearly 26, EUR yearly 4, USD hourly 3, GBP yearly 2,
  CAD/PLN/SGD yearly 1 each, counted/listed, never converted,
  annualised or pooled. Complete USD-yearly subset n=26: median
  midpoint $166,185, Q1 $126,250, Q3 $224,488, IQR $98,238,
  midpoint range $72,000–$281,250. Analyst-family (n=4) and Data
  Scientist (n=6) salary stats suppressed below n=8; no role
  salary claim, no external benchmark pooled. Disclosure rate is
  itself reported with a Wilson interval.
- Gap briefing against the labelled illustrative early-career
  reference profile (10 have / 9 learning / 11 none — not Victor's
  CV, not any real person's skills), ranked Analyst-family-first
  by Wilson lower bound: Data quality and Experimentation 4/11
  top, Data modelling and Looker 3/11, then A/B testing/BigQuery/
  dbt and Forecasting/Redshift 2/11; Machine learning, R,
  Snowflake, AWS, Spark and the rest of the gap set 0/11 in the
  family. Ranks separated by one or two mentions at n=11; advice
  carries the senior/remote/tech over-weight beside it. Three
  documented stdlib-`sqlite3` SQL queries reproduce headline
  tables from the committed CSVs as a cross-check.
- 28 tests passed, coverage 81.11% (single publish figure);
  black/ruff/mypy strict clean; notebook executed, 0 errors
  (committed CSVs only); offline rebuild from the pinned raw
  cache byte-identical 9/9 processed tables; Streamlit smoke on
  port 8502, HTTP 200 + health, real screenshot; orchestrator
  validate 11/11. CI never calls Jobicy; fresh CI has no raw
  cache, so the full offline byte-compare test skips by design
  there. Code MIT; listing terms are Jobicy's, attribution above
  and in the day README/`data/README.md`/dashboard.

## 2026-12-31 — Day 54: AI Product Review Insights

- Women's E-Commerce Clothing Reviews (Kaggle `nicapotato` v1,
  2018, CC0: Public Domain), downloaded 2026-12-31 via the AWS S3
  mirror (first route, first attempt); raw CSV 8,483,448 B SHA-256
  `bd93cc51…e36ee0` pinned in `data/data_source.json`, gitignored by
  exact path `data/raw/womens_clothing_reviews.csv` (multi-MB,
  regenerated by the fetch step), `synthetic: false`. Committed
  data is 15 processed CSVs (50,962 B) + `data_source.json` +
  `data/README.md` = 56,629 B, largest file 20,185 B, each <1 MB.
  23,486 rows, 10 named columns + leading index column verified as
  a 0-based sequence; text corpus 22,641 non-empty review bodies
  (845 empty, 1 title-only, excluded from text analysis only);
  title missing 3,810; missing Division/Department/Class 14 rows
  each raw (13 in corpus) shown as `Unknown`, never dropped;
  `Initmates` → `Intimates` in processed/display only, affecting
  1,502 raw rows (1,426 in corpus), all in Division Name, both
  counts published in `data_quality.csv`; duplicates counted, never
  deduped (6 groups, 7 rows beyond first, 0 conflicting-band);
  distinct Clothing IDs 1,206; Age 18–99 and Positive Feedback
  Count 0–122 descriptive only. 4–5★ is 77.06% of the corpus
  (17,448/22,641; 77.53% of all rows) and 82.24% of all rows are
  recommended — the positivity skew every accuracy is read against.
- **Roadmap deviation, deliberate:** the roadmap suggested UCI
  Online Retail / public reviews; Online Retail has invoice lines
  only, no review text or ratings. This day uses public reviews
  (Women's E-Commerce Clothing Reviews) and recommends nothing and
  predicts no churn. **Licence chain is weak, disclosed:** CC0 was
  granted by the Kaggle uploader over anonymised data from an
  unnamed retailer ("Anonymous but real source"); the AWS S3
  mirror was the download route and mirror byte-identity to Kaggle
  v1 is unverified beyond row/schema assertions and the pinned
  SHA-256. One retailer, one undated snapshot uploaded 2018,
  self-selected reviewers, no review dates — no time trend or
  repeat-customer analysis attempted.
- Protocol: text features from Review Text only (deny-list: Rating,
  Recommended IND, Positive Feedback Count, Title, Age, Clothing
  ID and categories never features; no `recommend*` in the
  lexicon). Original lexicon 101 positive / 102 negative words
  (17 negators, 8 intensifiers, 4 diminishers; negation flips the
  next hit within 3 tokens, intensifier ×1.5 / diminisher ×0.5),
  authored before validation, never tuned against the labels.
  Rating bands 1–2★ negative / 3★ mixed separate / 4–5★ positive;
  neutral predictions count as incorrect with coverage beside
  accuracy. TF-IDF 1–2 grams (min_df 5, max_df 0.40, 4,000
  features, sublinear, L2; own tokeniser/stopwords, negators
  retained) + joint KMeans k=10 locked a priori (seed 42,
  n_init 10, max_iter 300); k sweep {6,8,10,12} diagnostic only,
  k not chosen by silhouette. Deterministic theme IDs, stable
  sorts with explicit tie-breaks, offline rebuild byte-identical.
- Lexicon vs rating bands (n=19,818): accuracy **0.858412, below
  the always-positive majority baseline 0.880412** (always-negative
  0.119588), coverage 0.926834, covered accuracy 0.926176,
  macro-F1 0.680071, balanced accuracy 0.614761; per-class
  negative precision 0.765351 / recall 0.294515 / F1 0.425350
  (support 2,370), positive 0.934578 / 0.935007 / 0.934793
  (support 17,448) — 48.2% of 1–2★ reviews read lexicon-positive.
  Vs Recommended IND (n=22,641): accuracy 0.800627 vs
  always-recommend 0.818868, coverage 0.911886, covered accuracy
  0.877991, macro-F1 0.636265, balanced accuracy 0.583245. The
  lexicon is a high-precision negative flag with a published
  ceiling, not an accuracy headline; sentiment is not product
  quality.
- Themes k=10: T1 "Tops: fabric and look, mixed-to-negative"
  n=5,879, mean 3.808811, 17.09% 1–2★, 70.61% recommended;
  T2 3,763 / 4.086633; T3 sizing problem 3,273 / 4.106019;
  T4 jeans/pants 3,237 / 4.656163; T5 1,363 / 3.957447;
  T6 1,363 / 4.153338; T7 true-to-size praise 1,174 / 4.563884;
  T8 versatility 1,074 / 4.762570; T9 "Can't wait to wear it"
  784 / 4.331633 (`ca n't` tokenisation artefact disclosed);
  T10 "Compliments received" 731 / 4.808482, 98.22% recommended.
  Silhouette (4,000-review subsample, cosine): k6 0.008207,
  k8 0.008920, **k10 0.010263 selected**, k12 0.010638 — very
  low, published; clusters overlap and labels are interpretive
  names justified by top terms + examples. Priority cells
  (theme × department, n≥100 only): worst concern T1×Dresses
  n=652, 21.78% 1–2★, mean 3.622699, 64.72% recommended;
  strongest T10×Dresses n=255, 99.22% recommended, mean 4.847059.
  Term contrast (min df 100, counts beside every term):
  negative-associated `cheap`, `unflattering`, `disappointed`,
  `huge`, `returning`; positive-associated `compliments`
  (959 vs 9 docs) and `versatile` (534 vs 6), plus product nouns
  with zero negative-band documents read with their counts.
  Example reviews 36 rows, text ≤240 chars, no Age/Clothing ID.
- 33 tests passed, coverage 82.77%; black/ruff/mypy clean (mypy
  from inside the day folder); notebook 14 cells 0 errors
  (processed CSVs only); offline rebuild byte-identical (15/15
  processed CSVs + `data_source.json`); Streamlit smoke on a fresh
  port with real screenshot (147,467 B, 1400×1600); hand-validated
  headline accuracy/baseline, theme identity and priority cell
  exact; orchestrator validate 11/11 on the committed-tree
  equivalent (raw moved out, SHA-256 verified on restore).
  Caveats: **lexicon accuracy is below the majority baseline and
  reported that way**; themes describe these reviews only — not
  the clothing market, not current products, not non-reviewing
  customers; thin cells (n<100) flagged and never headline a
  finding; nothing causal, no return-rate/sales/churn estimate,
  not production.

## 2026-12-30 — Day 53: Customer Churn Prediction

- Iranian Churn (UCI 563, 2020, DOI 10.24432/C5JW3Z, CC BY 4.0),
  downloaded 2026-12-30; zip 41,943 B SHA-256 `696c3a18…ead66`,
  member `Customer Churn.csv` 131,728 B SHA-256 `90d5fb6b…dbe1`,
  both verified; raw CSV committed byte-identical as
  `data/raw/customer_churn.csv`, zip gitignored, `synthetic: false`.
  3,150 rows, 14 columns, 0 missing, no customer-ID column,
  495 churners (15.71% prevalence = PR-AUC baseline; dummy accuracy
  84.29% catches nobody). `Age` is a deterministic recode of
  `Age Group` and is dropped; primary model = 11 features,
  undisclosed-formula `Customer Value` excluded (ablation only).
- **Roadmap deviation, deliberate:** the roadmap suggested UCI
  Online Retail / e-commerce reviews, but Day 52 already used
  Online Retail II and retail has no churn label — a constructed
  inactivity label would import right-censoring and an arbitrary
  window. Iranian telecom churn has a purpose-built label: months
  1–9 behaviour, 3-month planning gap, recorded churn by month 12.
  One operator, calendar dates unpublished (donated 2020), label 0
  = not churned by month 12 (right-censoring), ≥3-month survivors
  only (left truncation); no transfer claim to retail/SaaS churn.
  Duplicates disclosed, never deduped: 314 exact-duplicate rows in
  162 groups (14 conflicting labels), grouped in every split/fold.
- Duplicate-grouped `StratifiedGroupKFold(5, shuffle, seed 42)`,
  fold 0 = locked test (633 customers, 100 churners, 15.80%),
  folds 1–4 pooled train (2,517 / 395). Tuning (logistic C grid,
  8 gradient-boosting configs, all 12 recorded), Platt calibration,
  thresholds, permutation importance and ablations use grouped
  out-of-fold predictions inside train only; locked configs refit
  on full train, test evaluated once. Locked logistic C = 10 (OOF
  PR-AUC 0.756417); locked HistGradientBoosting learning_rate 0.1,
  max_leaf_nodes 31, min_samples_leaf 50 (OOF 0.945180); OOF gap
  0.188763 ≥ 0.005, so gradient boosting is headline.
- Test PR-AUC: dummy 0.157978, complains/non-active rule 0.692733,
  logistic calibrated 0.787634, HGB calibrated **0.971431**
  (ROC-AUC 0.994250, Brier 0.020984, ECE 0.013651; uncalibrated
  Brier 0.022130, ECE 0.016876). Paired bootstrap 95% CIs (1,000,
  seed 42): headline vs dummy +0.813453 [0.784229, 0.843089], vs
  rule +0.278698 [0.186424, 0.374153], vs logistic +0.183797
  [0.122742, 0.254406]; calibrated−uncalibrated Brier −0.001146
  [−0.003449, 0.000925] (includes zero). Alert budgets (test):
  top 5% k = 32 precision 1.000000, top 10% k = 64 precision
  0.984375 / recall 0.630000 / lift 6.231094×, top 20% k = 127
  precision 0.771654 / recall 0.980000. Central labelled cost
  assumption (cost 10, save rate 20%, margin 200 illustrative
  units) → threshold 0.25: 113 alerts, TP 97, FP 16, precision
  0.858407, recall 0.970000, expected net value 2,750 units under
  the assumed save rate only.
- Ablations (train OOF): without `Status` HGB ΔPR-AUC −0.014817
  (0.945180 → 0.930363), logistic −0.003509 — no collapse, so the
  score is not merely detecting customers already disengaging;
  with `Customer Value` HGB +0.002382, logistic −0.001651 — the
  derived value adds essentially nothing. Permutation importance
  (headline, OOF): grouped usage block drop 0.513865, frequency of
  use 0.198680, subscription length 0.147680, call failure
  0.117279, complains 0.115804, status 0.087646, tariff plan
  −0.000038. Segments: complainers 82.99% churn (241), non-active
  47.31% (782) vs active 5.28% (2,368), contractual 2.45% (245,
  only 6 churners, small-cell). Retention waterfall 241 / 624 /
  0 / 923 / 1,362 = 3,150, with the non-active contractual segment
  empty in this file (blank rates, never fabricated 0% churn).
- 30 tests passed, coverage 83.95%; black/ruff/mypy clean;
  notebook 14 cells 0 errors; offline rebuild byte-identical
  (16/16 processed CSVs); Streamlit smoke port 8503 with real
  screenshot (110,152 B, 1400×1600); hand-validated headline test
  PR-AUC 0.971431 and precision@10% 0.984375 exact; orchestrator
  validate 11/11. Caveats: **0.971 is unusually separable — a
  property of this file's 9-month aggregates, not production
  performance**; offline prioritisation only, no uplift/revenue or
  causal claim (importance is predictive contribution), suspect
  `Status`/`Customer Value` timing unauditable without timestamps,
  one operator/one window, not a production churn system.

## 2026-12-29 — Day 52: E-commerce Product Recommendation Engine

- Online Retail II (UCI 502, Chen 2012, DOI 10.24432/C5CG6D,
  CC BY 4.0), downloaded 2026-12-29; zip 45,622,418 B SHA-256
  `572e3627…e67bfb`, xlsx 45,622,278 B SHA-256 `bcbe73b3…2e980`,
  both verified, workbook gitignored (45.6 MB). Committed derived
  extract: 5 quarterly interaction `csv.gz` (379,756 basket lines,
  1,393,124 B) + 5 description-count `csv.gz` (15,388 rows,
  180,266 B), deterministic gzip; committed `data/` 2,362,799 B,
  every file <1 MB, `synthetic: false`.
- **Disjoint cohort decision:** only sheet `Year 2009-2010` with
  `InvoiceDate < 2010-12-01` (extract max 2010-11-30 19:35), so
  zero transaction overlap with Days 10–12 (2010–2011, UCI 352);
  cost is sparser history. Cleaned cohort 385,427 lines / 4,239
  customers / 3,998 items / 18,192 invoices (plan expected 391,850
  lines; 6,423 difference is the locked exact-duplicate step).
  Cancellations excluded, never negative feedback; anonymous lines
  dropped; quantity/price not preference strength. Wholesale
  reorder prediction, not consumer storefront recommendation.
- Temporal next-basket protocol, no random split: validation train
  <2010-08-01, window [2010-08-01, 2010-10-01), 1,282 eligible;
  tuning on validation P@10 (primary, repeats included) only, all
  9 item-item + 4 ALS configs recorded. Locked item-item β=25,
  n_neighbours=10 (validation P@10 0.197660) and own-code implicit
  ALS f=32, α=5, λ=0.1, 10 iterations (0.198050) vs popularity
  0.094852; SVD fallback not triggered, runtime ladder step 0.
  Test train <2010-10-01, window [2010-10-01, 2010-12-01), 1,742
  eligible (mean relevant basket 25.085534, median 19, repeat
  share 0.304080, unseen share 0.041031), evaluated once; demo
  serves test-train-fitted models, no full-period refit.
- Test primary slice P@10: popularity 0.075832, item-item CF
  0.152985, ALS 0.162629 (P@5 0.094948 / 0.173594 / 0.188289;
  NDCG@10 0.092850 / 0.175012 / 0.197128; Recall@10 0.039135 /
  0.087286 / 0.112333; HitRate@10 0.481630 / 0.600459 / 0.668197;
  catalog coverage@10 0.002607 / 0.225756 / 0.225235). Paired
  bootstrap 95% CIs vs popularity (1,000, seed 42): item-item P@10
  +0.077153 [0.070149, 0.085077], ALS +0.086797 [0.079964,
  0.094835]. New-item slice (1,622 eligible) P@10: popularity
  0.029038, item-item 0.060296 (leads), ALS 0.055179. Segments
  P@10 (1 basket n=425 / 2–3 n=535 / 4+ n=782): popularity
  0.061882 / 0.073645 / 0.084910; ALS 0.148235 / 0.164860 /
  0.168926. Cold customers 701/2,443 (28.69%) served popularity
  top-10; unseen relevant 1,793 instances (139 distinct) cap
  recall; CF vs TF-IDF Jaccard@10 mean 0.209, median 0.111.
- 26 tests passed, coverage 83.26%; black/ruff/mypy clean;
  notebook 14 cells 0 errors; offline rebuild byte-identical
  (13/13 processed CSVs); Streamlit smoke port 8504 with real
  screenshot (105,582 B); hand-validated popularity P@10/NDCG@10
  exact (customer 12349). Caveats: wholesale, purchase ≠
  preference, Oct–Nov pre-Christmas seasonality, offline only (no
  uplift/revenue claim), identified customers, one retailer
  2009–2010; not a production recommender.

## 2026-12-28 — Day 51: Manufacturing Defect Analysis

- Steel Plates Faults (UCI 198, Buscema, Terzi & Tastle 2010,
  DOI 10.24432/C5J88N, CC BY 4.0), downloaded 2026-12-28; raw
  `Faults.NNA` (299,482 B) and `Faults27x7_var` (497 B) committed
  verbatim, `synthetic: false`. **Faults only**: all 1,941 rows are
  already faults — no defect-free plates, no production denominator,
  shares are among recorded faults, never defect/yield/quality
  rates; no timestamps or plate/shift/machine IDs, so no
  time-series/control-chart analysis and row order is never time.
- Pareto: Other_Faults catch-all 673 (34.67%, largest class),
  Bumps 402, K_Scatch 391, Z_Scratch 190, Pastry 158, Stains 72,
  Dirtiness 55; top-3 75.53%, largest named Bumps + K_Scatch
  40.86%. Fault mix by steel type Cramér's V 0.586 (A300 n=777
  Bumps 35.91%, K_Scatch 0.13% = 1; A400 n=1,164 K_Scatch 33.51%);
  steel type/thickness confounded (median 70 vs 40); thickness and
  conveyor epsilon² 0.334 / 0.203. Associations only, no causal
  claims; only steel type, thickness and conveyor length are
  upstream process context, the rest measures the fault itself at
  inspection.
- Stratified 60/20/20 split (1,164/388/389, seed 42); baselines
  first (majority dummy macro-F1 0.074); histogram gradient
  boosting selected by CV macro-F1 0.808 ± 0.035 on train only,
  test macro-F1 0.786520, bootstrap 95% CI [0.727921, 0.830768],
  balanced accuracy 0.780, macro PR-AUC 0.862; weakest Bumps F1
  0.658, dominant confusion Bumps ↔ Other_Faults; raw-14 ablation
  test 0.808 (derived indexes do not clearly earn their keep);
  winner probabilities overconfident (log loss 1.022 vs RF 0.695).
  Anomaly review queue descriptive only (IsolationForest 12/389,
  Mahalanobis 12, overlap 6, Jaccard 0.333; no ground truth).
  Leakage guard: none of the 7 indicators or the label in any
  feature matrix.
- 27 tests passed, coverage 86.90%; black/ruff/mypy clean;
  notebook 18 cells 0 errors; offline rebuild byte-identical;
  Streamlit smoke port 8504 with real screenshot (84,443 B).
  Caveats: faults-only/no denominator, no timestamps, catch-all
  largest class, inspection signature not process prediction, one
  undocumented 2010 source; not a production QC system.

## 2026-12-27 — Day 50: Supply Chain Delivery Delay Predictor

- Cargo 2000 Freight Tracking and Tracing (UCI 382, Metzger 2015,
  DOI 10.24432/C5559K, CC BY 4.0), downloaded 2026-12-27; raw CSV
  1,145,229 B committed as deterministic gzip (decompresses
  byte-identically, SHA-256 da40666b…984). DataCo (Mendeley V5,
  CC BY 4.0 verified on primary record) rejected on access gate
  (file host HTTP 403; mirrors not used); Olist (CC BY-NC-SA) and
  LaDe (CC BY-NC) rejected on licence.
- Label: outgoing-leg effective total > planned total, 1,105/3,942
  = 28.03% late. Booking-time planned features only; all actual
  durations excluded with a leakage-guard test. Stratified 60/20/20
  split (no timestamps/groups); baselines before ML; primary random
  forest selected by CV PR-AUC 0.585, test PR-AUC 0.564
  [0.506, 0.628], ROC-AUC 0.727 vs prevalence 0.280 and hops-rule
  0.276; precision@10% 59/79 = 0.747; threshold 0.210 from
  validation (5:1 cost assumption), TP 166 FP 262 FN 55 TN 306;
  calibration Brier 0.1685 → 0.1684 Platt; per-segment and
  prevalence-scenario tables; mitigation ideas as hypotheses.
- 28 tests passed, coverage 86.87%; black/ruff/mypy clean; notebook
  11 cells 0 errors; offline rebuild byte-identical; Streamlit
  smoke port 8505 with real screenshot. Caveats: one forwarder,
  five months, airfreight only, anonymised; "late" = route-map
  overrun, not customer lateness; not a production system.

## 2026-12-26 — Day 49: Predictive Machine Maintenance

- AI4I 2020 Predictive Maintenance Dataset (UCI Machine Learning
  Repository dataset 601, S. Matzka (2020), DOI 10.24432/C5HS5C,
  licence CC BY 4.0; introductory paper DOI
  10.1109/AI4I49448.2020.00023), downloaded 2026-12-26T14:10:39Z
  from the UCI static zip; raw `data/raw/ai4i2020.csv` committed
  byte-for-byte (522,048 bytes, SHA-256
  `dc6630cd9b1f0f853922fad78a1b6436570d3f1ec863f1dd5c4340ac56bc8a8e`),
  no raw values modified, MIT `LICENSE` covers code only and does
  not relicense the dataset. **Synthetic, simulated milling-process
  records — not measurements from real machines**: no result
  describes any real machine, factory or failure rate, nothing is
  a deployable maintenance system, and with no timestamp or machine
  identity this is contemporaneous classification, not forecasting,
  remaining-useful-life estimation or early warning with lead time.
  10,000 records x 14 columns, failures 339/10,000 = 3.39%
  (never-alert accuracy 96.61% catches nothing; accuracy never the
  headline; PR-AUC random baseline 0.034). `UDI`, `Product ID` and
  the five failure-mode columns (TWF/HDF/PWF/OSF/RNF) are never
  features. Documentation discrepancies disclosed, not repaired:
  TWF 46 in CSV vs 51 documented, RNF 19 vs 5, Type L 6,000 /
  M 2,997 / H 1,003 vs documented 50/30/20, `Machine failure` not
  exactly the OR of modes (9 failures with no mode; 18 mode-flagged
  non-failures, all RNF; 24 rows with multiple modes), header
  `UDI` vs UCI table `UID`; computed HDF/PWF/OSF rule flags exactly
  equal the published columns on all 10,000 rows. Stratified
  60/20/20 train/validation/test split (seed 42; 203/68/68
  failures), preprocessing fitted on train only, no resampling
  (class weights + threshold moving), validation reused for primary
  selection / Platt calibration / threshold choice (disclosed),
  test touched once; threshold minimises a labelled illustrative
  10:1 missed-failure:false-inspection cost on validation (an
  assumption, not measured cost data; 5:1 picks the same 0.242146,
  20:1 picks 0.017250). Headline: three of five failure modes are
  deterministic published rules, so ML scores largely measure rule
  recovery, and **the published rules beat the ML primary at its
  operating point** — rules strict (HDF or PWF or OSF) test TP 60,
  FP 0, FN 8, precision 1.000, recall 0.882 of 68 test failures,
  vs random-forest primary (engineered/rule-recovery features;
  validation PR-AUC 0.847 vs logistic raw 0.407, engineered 0.424)
  test PR-AUC 0.887013 (bootstrap 95% CI [0.806, 0.954]) and at
  threshold 0.242146 TP 55, FP 3, FN 13, precision 0.948, recall
  0.809. Alert budget: top 5% (100 of 2,000) precision@5%
  61/100 = 0.610, recall@5% 61/68 = 0.897; top 1% 19/20,
  precision 0.950; rules strict precision 1.000 with only 60
  alerts. Engineered features barely help logistic regression
  (test PR-AUC 0.413 vs 0.409 raw, identical config). Per-mode
  primary recall HDF 25/26, PWF 13/15, OSF 18/20, TWF 0/7,
  RNF 0/0 — random/tool-wear failures unpredictable by
  construction; a near-perfect score would indicate leakage.
  Calibration did not improve held-out Brier (calibrated 0.008686
  vs uncalibrated 0.008204, Platt on validation). Priority list:
  top 50 held-out test records by calibrated score, 48/50 post-hoc
  failures — a demonstration artefact ranking anonymous simulated
  records, not a maintenance work-order list. Score-bearing
  processed CSVs at 10 decimal places so hand-recomputed PR-AUC
  from committed scores matches within 1e-4 (verified diff
  3.01e-07). pytest 42/42, coverage 83.10%; black/ruff/mypy clean
  (15 files); notebook 15 cells 0 errors; Streamlit smoke ports
  8503 (tester) / 8504 (optimizer re-capture after KPI label fix),
  full-page screenshot 332,891 B (1400x2200); offline rebuild
  byte-identical (13 processed CSVs + `data/data_source.json` +
  raw CSV SHA-256-identical, no network); orchestrator validate
  11/11. `data/` total 1,437,541 bytes incl. `data/README.md`
  (<5 MB), largest file raw CSV 522,048 bytes (<1 MB).

## 2026-12-25 — Day 48: Emergency Service Coverage Analyzer

- NYC Open Data, DCP Facilities Database (ji82-xba5, listed Jul
  2026) + DOHMH Modified Zip Code Tabulation Areas (pri4-ifjk),
  fetched live 2026-12-25 (`synthetic: false`): 219 firehouses and
  35 FDNY ambulance stations analysed as two separate layers, never
  pooled, from a committed 285-row superset so the 31 excluded
  rows (25 NYCHHC emergency-medical-station rows, role as ambulance
  bases undocumented; 6 legacy `EMERGENCY MEDICL STN` rows) are
  counted and auditable, against 178 MODZCTAs, 2018 ACS 5-year
  residential population 8,443,636 on 2010 boundaries. Six frozen
  Socrata queries, fetched == count(*) asserted; FDNY Firehouse
  Listing (hc8x-tcnd) cross-check matches the fire layer exactly
  (219; Bronx 34 / Brooklyn 66 / Manhattan 48 / Queens 51 /
  Staten Island 20), no equivalent EMS cross-check. No
  street-address fields fetched or committed. Geometry branch B:
  full MODZCTA geometry gzipped to 1,113,969 bytes (≥ 950,000-byte
  gate), cache not committed, SHA-256 recorded; committed
  geometric centroids + simplified display polygons (0.0005°,
  79,949 → 5,879 vertices) carry the analysis, `data/` total
  280,544 bytes incl. `data/README.md`. Caveat-first, no ranking:
  every distance is a straight-line (haversine, R = 6,371 km)
  centroid-to-nearest-listed-station proxy — not travel distance,
  response time, service quality or safety; longer proxy is never
  'uncovered' or 'unsafe'. Headlines: population-weighted median
  proxy fire 0.56 km (mean 0.66) vs EMS 1.73 km (mean 2.18);
  ≤1.0 km population share 82.6% (6,978,229/8,443,636) vs 19.2%
  (1,619,308/8,443,636); >2.0 km band 1.3% (107,494, 4 areas) vs
  42.6% (3,600,289, 88 areas); no listed station within 1 km:
  17.4% vs 80.8%; assigned-population median per station 31,125
  (72/219 firehouses assigned zero areas, max 151,806) vs 176,211
  (0/35 zero, max 599,743); single Staten Island EMS station
  assigned 474,101 (all 12 Staten Island areas); sensitivity
  footnote EMS+NYCHHC deduplicated (51 stations) weighted median
  1.49 km, >2.0 km share 37.6%. pytest 33/33, coverage 73.20%;
  black/ruff/mypy clean; notebook 17 cells 0 errors; Streamlit
  smoke port 8513, full-page screenshot 367,974 B; offline rebuild
  byte-identical.

## 2026-12-24 — Day 47: Restaurant Food Safety Inspection Analytics

- NYC Open Data, DOHMH New York City Restaurant Inspection Results
  (43nn-pn8j), fetched live 2026-12-24 (`synthetic: false`):
  inspections dated Jan 2025–Nov 2026 (23 complete months, active
  establishments only; December 2026 incomplete and excluded,
  1900-01-01 sentinel rows counted in the data-quality panel). Two
  layers from 18 anonymous Socrata requests, every Layer A group-by
  asserted to sum to the window count: exact full-window aggregates
  (174,133 citation rows, 26,272 distinct CAMIS) plus a
  deterministic 10% CAMIS-cluster sample (`camis::number % 10 = 0`,
  17,684 citation rows / 2,637 establishments / 5,463 inspections)
  for inspection-grain grades/scores, repeats, re-inspection
  timing and closures. Privacy allowlist enforced:
  name/address/phone/lat-long never fetched or committed,
  borough/ZIP aggregation only, no CAMIS-level dashboard display.
  Caveat-first, no safety ranking: scores/grades are point-in-time
  visit results under outcome-dependent re-inspection, B/C only
  from re-inspections, Z/P/N pending states censor recent months,
  counts are not rates. Sample validation max difference 1.785 pp
  (Queens 24.52% vs exact 26.30%) exceeded the original 1.0 pp
  gate; cluster-robust uncertainty (Queens SE 1.175 pp delta /
  1.173 pp bootstrap, 95% interval [22.22, 26.83] containing the
  exact share, z=1.52, only 2 of 51 diffs >1 pp, max standardized
  diff 1.73, P(max borough diff >1 pp)=0.76 at this design, ~13×
  design effect vs the naive row SE) shows an ordinary cluster
  draw, so the gate was amended to max standardized diff ≲2 and
  sample findings ship with the published uncertainty and residual
  deterministic-modulo caveat — no redesign, re-fetch or
  modulo-digit change. Headlines: monthly citation rows 6,652
  (Jan 2025) to 9,539 peak (Aug 2026); critical 53.8% of 170,910
  applicable citations exact vs 79.4% of 5,256 coded sample
  inspections with ≥1 Critical (grains kept apart); top code 10F
  14.1% of rows, top-10 codes 64.6%; repeat code 68.7% pooled
  (1,080/1,571), stratified 54.9%/80.4%/93.4% at 2/3/4+
  inspections; poor Cycle Initials re-inspected 27.7% within 60
  days, median 85 days (738 observed pairs, 259 censored);
  closure-action inspections 218/5,463 (4.0%), enforcement events
  not permanent shutdowns. pytest 38/38, coverage 76.88%;
  black/ruff/mypy clean; notebook 32 cells 0 errors; Streamlit
  smoke port 8504, full-page screenshot 791,708 B; offline rebuild
  byte-identical.

## 2026-12-23 — Day 46: City Complaint Intelligence Dashboard

- NYC Open Data, 311 Service Requests from 2020 to Present
  (erm2-nwe9), fetched live 2026-12-23 (`synthetic: false`):
  November 2026 cohort of 332,631 requests created
  2026-11-01–2026-11-30, status as of fetch. Two layers from 12
  anonymous Socrata requests, every group-by asserted to sum to the
  cohort count: exact full-cohort aggregates (agency/borough ×
  status and complaint type, daily, ZIP, channel, data-quality
  conditional counts) plus a deterministic 5% sample
  (`unique_key % 20 = 0`, n=16,621) for response-time, backlog-age
  and grid-cell distributions, validated against exact shares
  (maximum difference 0.363 pp). Privacy allowlist enforced:
  addresses/street fields never fetched, coordinates rounded to
  3 dp before any write, 0.01° grid cells with sampled count <5
  suppressed, no row-level browsing. Headlines: NYPD+HPD 71.2% of
  exact volume; Illegal Parking 17.2% and HEAT/HOT WATER 13.4%
  (case variants merged, disclosed; November heating-season onset,
  not a typical month); sample median response 0.29d, p90 8.74d
  among validly closed requests only — censoring caveat, read
  beside % still open and backlog age, not a league table; exact
  backlog 37,295 (11.2%), HPD 53.0% of backlog; Brooklyn 32.0% of
  counts (counts ≠ rates, no population denominator). Closure
  1/3/7/14-day shares are descriptive benchmarks, not NYC SLA
  targets. pytest 30/30, coverage 70.14%; black/ruff/mypy clean;
  notebook 23 cells 0 errors; Streamlit smoke port 8505,
  full-page screenshot 927,170 B; offline rebuild byte-identical.

## 2026-12-22 — Day 45: Login Activity Anomaly Detector

- **Synthetic only** (`synthetic: true`, seed 42, committed generator
  in `src/data_pipeline.py`, no network fetch): 84,605 events, 400
  pseudonymous users, IP addresses only from RFC 5737 TEST-NET-1/2/3,
  fictional regions, simulated timestamps; scored prevalence 2.416%.
  No number estimates performance on a real identity provider and no
  threshold should be deployed; circularity caveat front and centre
  (detector evaluated on the same generator family that produced its
  training data; S1–S3 probe, not remove, that). Roadmap "NLP" is
  boilerplate — login logs have no free text; deterministic reason
  codes are explainability, not NLP. Methods: causal per-user-history
  features (49 numeric + 2 categorical; current `auth_result`,
  labels, episode ID, raw IDs, absolute timestamp, archetype and
  hard-negative tag deny-listed, test-enforced), pre-registered
  outcome-free rules R1–R7, logistic vs IsolationForest vs
  HistGradientBoosting, winner by full-validation PR-AUC (HistGB
  0.962342; logistic 0.822837 calibrated-score vs 0.824251 raw grid,
  logit-clipping ties disclosed; IsolationForest 0.673976; rules
  0.271700), Platt calibration on val-A, threshold 0.040582 on val-B
  (lowest with FPR ≤ 1%), test scored once, per-type/episode recall,
  archetype FPR, calibration, reason codes, prevalence scenarios and
  S1 held-out-type / S2 parameter-shift / S3 unseen-user
  sensitivities. Headlines: test TP349 FP174 TN16551 FN25, precision
  0.667304, recall 0.933155, FPR 0.010404, PR-AUC 0.944028, ROC-AUC
  0.996989, Brier 0.003634, ECE 0.001092, 305.87 alerts/10k; T1
  90/90, T2 69/69, T3 61/84, T4 61/61, T5 68/70, episodes 208/231;
  S1 spraying 491/507, S2 0.626/0.858, S3 0.707/0.921; scenario
  precision 0.697 @2.5%, 0.311 @0.5%, 0.082 @0.1%, 0.009 @0.01%.
  pytest 33/33, coverage 77.03%; black/ruff/mypy clean; notebook 19
  cells 0 errors; Streamlit smoke port 8503, screenshot 355,935 B;
  orchestrator validate 11/11; offline rebuild byte-identical.

## 2026-12-21 — Day 44: Network Intrusion Detection

- RT-IoT2022 via UCI (id 942, **CC BY 4.0**, attribution S., B. &
  Nagapadma, R. 2023, DOI 10.24432/C5P338), fetched live 2026-12-21
  (`synthetic: false`): 123,117 flows × 85 columns. UNSW-NB15
  (academic-only, no redistribution, official download inaccessible),
  CICIDS2017 (vague licence, leakage) and NSL-KDD (official download
  withdrawn) verified and rejected; no Kaggle mirror, no synthetic
  substitute. Central finding: 104,244 of 122,506 non-conflicting
  flows (85.1%) are exact duplicates after dropping
  identifiers/ports (611 conflicting-label rows dropped first);
  DOS_SYN_Hping 94,659 flows = 57 distinct patterns. Analysis
  population 18,262 distinct patterns (34.5% attack) with duplicate
  multiplicity retained and row-weighted sensitivity published.
  Methods: deny-list (id/ports), conflict-drop, dedup,
  stratified-by-category 60/20/20 split (10,956/3,651/3,655, seed
  44), prevalence + 6-feature simple logistic baselines, logistic vs
  HistGradientBoosting vs RandomForest, winner by validation PR-AUC
  (0.99927), threshold 0.379 from validation FPR≤1% rule,
  per-category recall, per-device FPR, calibration, permutation
  importance, fingerprint/leave-one-category-out/prevalence
  sensitivities. Headlines: test TP1258 FP21 TN2370 FN6, precision
  0.984, recall 0.995, FPR 0.88%, PR-AUC 0.99962, ROC-AUC 0.99980,
  Brier 0.00533, ECE 0.0032; simple baseline test PR-AUC 0.72052,
  recall 0.45174; Wipro_bulb FPR 6.82% (3/44) vs MQTT_Publish 0.12%
  (1/828); `flow_iat.min` permutation importance 0.169 vs next
  0.0006; leave-one-attack-out ARP recall 70.7%, Slowloris 99.1%;
  scenario precision 0.534 at 1% prevalence, 0.102 at 0.1%.
  Benchmark ≠ production IDS (one IoT lab, staged tools, three
  normal patterns, inverted flow prevalence). Tester caught
  run-to-run nondeterminism (hash-seed row order + multithreaded
  reductions); fixed with `source_row` sort + single-thread pinning,
  all numbers regenerated. pytest 26/26, coverage 83.40%;
  black/ruff/mypy clean; orchestrator validate 11/11; offline
  rebuild byte-identical.

## 2026-12-20 — Day 43: AI Phishing Email Detector

- Nazario phishing corpus 2023–2024 (CC BY 4.0, attribution Jose
  Nazario; 419+403 parsed, 718 kept after dedupe) vs SpamAssassin ham
  2002–2003 (easy 2,500→2,464, hard 250→240; **no licence granted,
  copyright remains with senders**, no CC claim; spam 500→470
  transfer-only), fetched live 2026-12-20 (`synthetic: false`).
  Redacted truncated extracts committed (<1 MB each); raw downloads
  git-ignored cache and removed. Era/source confound front and centre:
  phishing 2023–24 vs legitimate 2002–03 mail is not modern-inbox
  performance and not a production filter. Methods: exact-dedupe,
  group-disjoint 60/20/20 split (2,052/685/685, 2,947 groups, zero
  overlap), corpus-identity artefact scrub (caught in run 1),
  prevalence + lexicon baselines, TF-IDF logistic regression vs
  TF-IDF+engineered (winner by validation PR-AUC 0.9896 vs 0.9878),
  threshold 0.470 from validation FPR≤1% rule, exact coef×TF-IDF
  explanations, Streamlit paste-an-email prototype from committed
  coefficient tables. Headlines: test TP141 FP6 TN535 FN3, precision
  0.959, recall 0.979, FPR 1.11%, PR-AUC 0.9977, ROC-AUC 0.9994,
  Brier 0.0208, ECE 0.100; lexicon test PR-AUC 0.523, recall 0.222;
  hard-ham FPR 10.42% (5/48) vs easy-ham 0.20% (1/493); temporal
  2023→2024 PR-AUC 0.9928; spam transfer only 25.5% flagged.
  pytest 29/29, coverage 78.65%; black/ruff/mypy clean; orchestrator
  validate 11/11; offline rebuild byte-identical.

## 2026-12-19 — Day 42: EV Charging Infrastructure Gap Analyzer

- AFDC via NLR (U.S. DOE Alternative Fuels Data Center) WA public EV stations, 17 CSV pages fetched live 2026-12-19 (`synthetic: false`): 3,263 stations, 9,223 public ports (13 L1 / 6,708 L2 / 2,502 DCFC, 565 DCFC stations); WA DOL registrations via data.wa.gov (ODbL 1.0) county history 4,641 rows (119 months x 39 counties, 2017-01–2026-11) + state history 119 rows, latest Nov 2026 county sum 296,925 EVs vs state file 305,661 (246,636 BEV + 59,025 PHEV, 2.86% gap, never mixed); WA OFM April-1 2026 population (Public Domain, King 2,424,700, state 8,176,300); Census TIGERweb generalised boundaries (39 polygons, 30,989 bytes). Methods (all original, numpy/pandas only, no geopandas/sklearn models): ray-casting point-in-polygon county assignment (3,262 inside, 0 nearest-assigned within 5 km, 1 Bothell station/2 ports unassigned, kept in state totals), unweighted median-county benchmark, equal-weight percentile priority composite (shortfall, inverse coverage, 36-month EV CAGR, inverse DCFC-per-BEV) with drop-CAGR sensitivity, four from-scratch forecast models in a chronological 84/35-month holdout, winner by pre-registered WAPE. Headlines: median county 49.44 ports per 1,000 EVs (Grant 49.4382; 39.73 excluding 16 small-EV-base counties) vs state aggregate 30.17; King 142,250 EVs (47.9%) / 3,971 ports (43.1%) at 27.92 per 1,000 EVs, 163.8 per 100k population; Mason thinnest substantive 11.59 (19 ports, zero DCFC), Snohomish 16.12, Adams 410.60 corridor/small-base, Kittitas 110.22 among ≥1,000-EV counties; shortfall to median benchmark 6,231 ports (King 3,062, Snohomish 1,262, Pierce 597, Clark 430, Kitsap 306 = 90.8%; 1,235 vs aggregate benchmark); priority Garfield #1 (88.16, small-base artefact, shortfall 1), Mason #2 (84.54, first substantive), Snohomish 73.68, Pierce 73.03, Clark/Island 69.08, Klickitat 67.11, Kitsap 66.45, King 65.79, Cowlitz 65.13 (drop-CAGR Spearman ρ 0.934, overlap 8/10); ridge-Fourier wins holdout WAPE 6.88% (MAE 17,360, R² 0.7917, bias −12,658) vs log-trend 7.12% / seasonal naïve 27.28% / naïve 32.24%, forecasts 596,023 EVs Nov 2028 (+95.0%, approx. 95% interval 563,432–628,613; sensitivities 576,396 / 584,242), ports needed 17,985 (+8,762, 4,381/yr) vs 2023–2025 survivor pace 1,351/yr and 2026 YTD 1,971 by November; annual state ratio 24.37 (Dec 2017) → 25.49 (Dec 2025) → 29.99 (Nov 2026). Caveats: coverage is not demand met (no utilisation/pricing/reliability/home-workplace/corridor data), AFDC operator-reporting completeness (3.62% last confirmed >1 year ago), survivor-biased open dates, generalised boundaries, county-vs-state gap, ridge extrapolation aggressive (+11.4% first step) and presented as a scenario. pytest 36/36, coverage 78.84%; black/ruff/mypy clean; orchestrator validate 11/11; offline rebuild byte-identical.

## 2026-12-18 — Day 41: Solar Energy Generation Analyzer

- SMARD (Bundesnetzagentur) filter 4068, DE realised PV feed-in (measured, excludes behind-the-meter self-consumption), hourly 2023 warm-up + analysis 2024-01-01–2026-12-17 (34,728 committed hourly rows, 1,082 Berlin days, CC BY 4.0) vs Open-Meteo archive ERA5 weather (modelled, CC BY 4.0) for Hamburg, Berlin, Cologne, Frankfurt and Munich (5,410 city-days, `timezone=UTC`, Berlin aggregation in pandas); `synthetic: false`, daily totals cross-checked vs SMARD day blocks 0.00% on three days. Methods: trailing-365-day P99 capacity-factor proxy + ridge trend term for the capacity-growth confound, modelled city yield = radiation × assumed PR 0.80 (0.75/0.85 sensitivity) kept separate from realised national yield, Pearson correlations pooled/per-year/per-city, chronological 80/20 holdout (train 865 d, test 217 d 2026-05-15–2026-12-17) of seasonal-naïve lag-364 vs radiation-only OLS vs ridge (radiation + cloud + temperature + trend + Fourier K=2, alpha 1.0), winner by pre-registered WAPE. Headlines: radiation r = 0.970 (cloud −0.636, temperature 0.770; standardised ridge cloud −9.21 vs radiation +120.25 GWh/SD); Munich 2.900 vs Hamburg 2.518 kWh/kWp/day (+15.2%); realised yield 54.75 → 59.63 → 65.92 GWh per kWh/m² (2026 partial), P99 hourly 36.19 → 51.27 GW (+41.7%), mean CF proxy 0.189 → 0.194 → 0.206; ridge wins holdout WAPE 9.17% (MAE 24.36 GWh, R² 0.959, bias −10.69 GWh) vs OLS 12.78% / seasonal-naïve 29.99%, trend +14.44 GWh/day/yr ≈ 7.7% implied fleet growth. Caveats: feed-in excludes self-consumption, ERA5 modelled GHI, unweighted 5-city mean, PR assumed, CF proxy not nameplate, partial 2026, seasonally narrow holdout, not a site/production estimate. pytest 36/36, coverage 76.17%; black/ruff/mypy clean; orchestrator validate 11/11; offline rebuild byte-identical.

## 2026-12-17 — Day 40: Electricity Consumption Forecast

- SMARD (Bundesnetzagentur) filter 410, DE total load, hourly MWh 2024-01-01–2026-12-16 (25,944 hours, 1,081 Berlin days, CC BY 4.0; EIA needs a key, ENTSO-E a token — both rejected, NESO fallback unused). Four original models (naïve, seasonal naïve, additive Holt–Winters from scratch, ridge on trend + day-of-week + annual Fourier K=3 + fixed-holiday/Christmas dummies) in a 26-origin rolling-origin backtest, horizon 28: seasonal ridge wins both series by pre-registered pooled WAPE — daily total 3.25% (MAE 40,798 MWh) and daily peak 3.35% (MAE 1,985 MW) vs naïve 7.84%/7.92%, seasonal naïve 5.00%/4.88%, Holt–Winters 4.39%/4.13%. Forecast peak 72.4 GW on 2027-01-13 ~11:00 Berlin (80% 69.1–76.3 GW); Christmas trough 1,065 GWh 2026-12-26; Wed index 1.063 / Sun 0.855, Jan 1.131 / Aug 0.899; interval coverage 79.4%/94.5% at nominal 80/95 (calibration check). Calendar seasonality only — no weather (worst errors are weather days), movable holidays unmodelled, national aggregate, not for grid operation. pytest 26/26, coverage 84.58%; black/ruff/mypy clean; orchestrator validate 11/11; offline rebuild byte-identical.

## 2026-12-16 — Day 39: Mortgage Affordability Scenario Calculator
- Interactive mortgage sensitivity calculator: original amortisation engine (P&I, PITI+PMI+HOA, schedule, DTI, bisection max-price solver, refinance break-even, OLS elasticity) + Streamlit app (state presets, sliders, DTI gauge, sensitivity table, save/compare 3 scenarios).
- Data: Freddie Mac PMMS via FRED (30-yr 7.23%, 15-yr 6.51%, 2026-12-10; 154 weekly obs) + Zillow ZHVI Dec-2025 / Census ACS 2025 state inputs reused from Day 37. Tax/insurance/PMI labelled assumptions; not lending advice.
- Findings: 17/51 states clear 28% front DTI (median 32.73%); reference PITI $2,268.06/mo; stress +2pp leaves 1 state clearing, combined 0; rate elasticity 0.705.
- Quality: pytest 41/41, coverage 81.99%, black/ruff/mypy clean, orchestrator validate 11/11, notebook 18 cells 0 errors, Streamlit smoke HTTP 200 + health, offline rebuild byte-identical.

## 2026-12-15 — Day 38: Property Price Estimation Model

- Ames Housing data (Ames, Iowa Assessor's Office, compiled by Dean De Cock (2011), *Journal of Statistics Education* 19(3), via jse.amstat.org; freely available with attribution — no Creative Commons/public-domain licence stated or claimed, no endorsement implied; committed slim extract drops `Order`/`PID`, source download git-ignored by exact path and deleted). Sector Housing, Phase 3 — Domain analytics + risk (Days 31–45). Primary population n = 2,925 (2006–2010 sales, all sale conditions minus 5 documented `Gr Liv Area > 4000` outliers); leakage deny-list (`Order`, `PID`, `SalePrice`, `Sale Type`, `Sale Condition`, `Mo Sold`, `Yr Sold`, `Misc Val` never features); 76 features, structural NA as `"None"`, training-fold imputation, one-hot categoricals; 5-fold shuffled seed-42 OOF, median + $/sq-ft baselines, Ridge/RandomForest/HistGradientBoosting on `log1p(SalePrice)` with frozen hyperparameters, raw-target HGB non-selectable comparator, no tuning/holdout/smearing correction. Headlines: Ridge-log won with MAE $13,044.34, RMSE $19,455.32, MAPE 7.996891%, median APE 5.363232%, bias −$613.14, 93.504274% within ±20%, R² 0.938641, RMSLE 0.117057 (baselines $55,737.44 / $38,429.73; RandomForest $15,663.23; HGB-log $13,686.53; HGB-raw $13,706.86). Error by price band (headline): n 237/1,016/798/638/236, winner MAE $12,858.18/$9,148.85/$11,184.95/$16,097.84/$28,034.15, bias +$8,688 → −$11,156. Sensitivities: temporal-2010 $14,491.79, neighbourhood-GroupKFold $14,735.93, Normal-only $11,187.17, include-outliers $14,925.18. Caveats: historical Ames 2006–2010 sample incl. housing crisis (2010 partial), nominal period dollars, not a valuation/appraisal/listing/lending/tax assessment, no prediction is a current price; actual-price banding mechanically over-predicts the bottom band and under-predicts the top (regression to the mean); random folds flatter generalisation; permutation importance is model reliance, not causation. 5 charts, Streamlit dashboard (5 tabs, caveat banner, bounded what-if estimator), SQL Q1–Q6 with pandas parity, notebook with error diagnostics. pytest 32/32, coverage 91.34%; black/ruff/mypy clean; orchestrator validate 11/11, no exemption; offline rebuild byte-identical from committed slim extract; committed data/ 1,380,224 bytes (largest 915,024 bytes).

## 2026-12-14 — Day 37: Housing Affordability Dashboard

- Zillow Research ZHVI/ZORI (through 2026-10, attribution, no endorsement implied) + U.S. Census Bureau ACS 1-year 2021–2025 (public domain; Puerto Rico excluded to match ZHVI's 51 states) + FHFA House Price Index (through 2026Q3; not endorsed/certified by FHFA). Sector Housing, Phase 3 — Domain analytics + risk (Days 31–45). State panel 51 × 2021–2025 = 255 rows (annual-mean ZHVI headline, December sensitivity column, ACS MOEs carried, partial 2026 excluded); metro price-to-rent U.S. + top 25 by ZHVI SizeRank, joined on RegionID, monthly 2015-01…2026-10 (3,692 rows); FHFA purchase-only (SA) primary + all-transactions (NSA) sensitivity, growth only, never levels/ratios. Headlines: 2025 median state price-to-income 4.10 years (Hawaii 7.89 highest, West Virginia 2.80 lowest); median-state rent-to-income 19.89% in 2025 vs 18.73% in 2021 (Florida 27.70% highest); 2021→2025 median-state ZHVI +16.54% vs ACS income +22.84% and gross rent +34.65% nominal, price-to-income rose in 29/51 states; FHFA−ZHVI growth gap median +6.47 pp (Vermont +18.42 pp, California −2.46 pp); metro price-to-rent 2026-10 U.S. 15.87, San Francisco 27.29 highest, Chicago 13.96 lowest. Caveats: ZHVI typical home value ≠ median sale price; ZORI market rent ≠ ACS gross rent (no state ZORI; never averaged/spliced/jointly ranked); screening ratios ≠ mortgage affordability, no buy/rent advice; rent-to-income all-household denominator is a proxy ≠ renter burden and the 30% threshold does not apply; nominal throughout, ACS years are separate surveys (MOEs shown). Tile-grid affordability map (51 tiles, both 2025 ratios) + 4 further charts, Streamlit dashboard (5 tabs, caveat banner), SQL Q1–Q6 with pandas parity, no Power BI pack (non-additive ratios). pytest 30/30, coverage 82.57%; black/ruff/mypy clean; orchestrator validate 11/11, no exemption; offline rebuild byte-identical from committed slim extracts; 13 large downloads git-ignored by exact path and deleted before validate; committed data/ 1,383,751 bytes (largest 509,595 bytes).

## 2026-12-13 — Day 36: Hotel Competitor Rate Intelligence

- Antonio, N., de Almeida, A. & Nunes, L. (2019), *Hotel booking demand datasets*, Data in Brief 22, 41–49 (DOI 10.1016/j.dib.2018.11.126, CC BY 4.0), via the TidyTuesday mirror (2020-02-11): same 119,390 bookings as Days 34–35 (Resort Hotel 40,060; City Hotel 79,330; arrivals 2015-07-01–2017-08-31). Achieved-rate intelligence only — `adr` is the PMS per-night rate on completed stays, not a published rack/BAR rate and not scraped/live competitor pricing (no scraping); two properties in different markets (Algarve resort vs Lisbon city), not a competitor set, so the index is vs the combined two-property market (=100), never ARI/MPI/RGI, and there is no occupancy denominator or RevPAR. Arrival-cohort grain, headline room-night-weighted realised ADR with eligibility `nights > 0 AND 0 < adr ≤ 1,000` (upper bound excludes zero realised bookings): Resort 97.60 (28,270 eligible realised bookings, 118,873 room-nights, index 94.7), City 107.92 (45,149, 133,386, index 104.7), combined 103.05, currency units as recorded; include-`adr ≤ 0` sensitivity 96.77 / 106.50 (brief anchor corrected: 1,747 Check-Out bookings with `adr ≤ 0`, not 1,067; exact duplicates 31,994 kept). Seasonality flips the ranking (Resort Aug mean ADR 174.91/index 120.5, Jan 49.43/72.4; City Nov index 123.4, Aug 77.3; ≤3 obs per calendar month); YoY 14 matched months only, mean Resort +13.1%, City +20.2%. Room-type premiums vs modal base code A both hotels, within-hotel only (Resort H +145.1% n=350; City G +130.3% n=313); channel parity vs Direct gross-only, crude + month-standardised (TA/TO 79.5→80.7 Resort, 88.6→88.9 City; Corporate Resort 45.3→67.2; GDS City only 104.6→107.1 n=152, Resort absent not zero; Undefined small-n unranked and not charted). Lead-time survivor curve (City 366+ realised 110.67 vs booked 82.88, 71.1% did-not-stay) and deposit/meal/customer/weekend/LOS tables with small-n flags (Non Refund realised 93 of 14,587, 99.36% did-not-stay). Forecast Sep–Dec 2017 scenario (not promise/pricing recommendation): seasonal-naive-with-drift vs damped Holt-Winters on log ADR, 9-origin rolling backtest h=1–4, pre-registered pooled-MAPE winner — drift both hotels (Resort 6.91% vs 8.64%; City 10.57% vs 10.59% tie rule), plain seasonal-naive reference and loser forecasts published, 80% backtest-residual intervals. SQL Q1–Q8 with pandas parity, Power BI additive facts (population column) + DAX, no .pbix. pytest 32/32, coverage 80.47%; black/ruff/mypy clean; orchestrator validate 11/11; offline rebuild byte-identical from committed slim gzip parts; raw `hotels.csv` git-ignored by exact path and deleted before validate.

## 2026-12-12 — Day 35: Hotel Reservation Cancellation Predictor

- Antonio, N., de Almeida, A. & Nunes, L. (2019), *Hotel booking demand datasets*, Data in Brief 22, 41–49 (DOI 10.1016/j.dib.2018.11.126, CC BY 4.0), via the TidyTuesday mirror (2020-02-11): same 119,390 bookings as Day 34 (Resort Hotel 40,060; City Hotel 79,330; arrivals 2015-07-01–2017-08-31); target did-not-stay 44,224 (37.0% = 43,017 Canceled + 1,207 No-Show). Leakage-free allow-list features (`reservation_status`, `reservation_status_date`, `assigned_room_type`, `country`, `agent`, `company` excluded, test-enforced), temporal split train arrivals <2017-01-01 (n=78,703, prevalence 36.2%) / test Jan–Aug 2017 (n=40,687, 38.7%), threshold frozen on Jul–Dec 2016 validation. Hist. gradient boosting ROC-AUC 0.846, PR-AUC 0.805, Brier 0.155; logistic regression 0.832/0.796/0.156; prevalence baseline PR-AUC 0.387, Brier 0.238; booking-time sensitivity (five late features dropped) HGB 0.793. Risk tiers 12.4%→92.2% observed (lift 0.32×→2.38×); frozen threshold 0.18 precision 0.569/recall 0.883; calibration imperfect in middle deciles; segment ROC-AUC Resort 0.852 / City 0.842, Direct 0.773 vs TA/TO 0.841. Non Refund deposit 99.4% did-not-stay (14,494/14,587) flagged as recording/process signal, not behaviour; associations only, aggregate operational suggestions, never individual-guest refusal. SQL Q1–Q6 rate tables with pandas parity, Power BI daily fact + DAX (no .pbix), model card. pytest 27/27, coverage 72.87%; black/ruff/mypy clean; orchestrator validate 11/11; offline rebuild byte-identical from committed slim gzip parts; raw `hotels.csv` git-ignored by exact path and deleted before validate.

## 2026-12-11 — Day 34: Hotel Revenue Performance Dashboard

- Antonio, N., de Almeida, A. & Nunes, L. (2019), *Hotel booking demand datasets*, Data in Brief 22, 41–49 (DOI 10.1016/j.dib.2018.11.126, CC BY 4.0), via the TidyTuesday mirror (2020-02-11): 119,390 bookings, arrivals 2015-07-01–2017-08-31 (Resort Hotel 40,060; City Hotel 79,330). Night-date grain: Resort 119,887 occupied room-nights, ADR 97.60 (118,873 eligible nights), revenue proxy 11,601,914.03; City 135,153 room-nights, ADR 107.92 (133,386 eligible), 14,394,410.18; combined 255,040 room-nights, ADR 103.05 (money in currency units as recorded; currency not stated in the source). Arrival-cohort grain: cancellation Resort 27.8%, City 41.7%, combined 37.0% (43,017 Canceled + 1,207 No-Show); cancelled bookings 154,217 room-nights / 16,727,237.12 at booked rate (proxy, not realised revenue); cancellation rises with lead time (Resort 6.5% at 0–7 days, n=8,938, to 41.6% at 181+ days, n=7,744; City 12.2%, n=10,808, to 64.1%, n=16,948) — associations, not causal effects. Occupancy and RevPAR are not observed (no room inventory): occupancy index only (95th-percentile day = 100; references Resort 183, City 224 occupied room-nights/day, night-dates 2015-08-01–2017-08-31) plus labelled scenario occupancy/RevPAR with explicit assumed rooms (Resort, 762-day window, assumed 190 rooms: 79.0% / 75.30). Channel/segment mix for both taxonomies, weekday profile, day/week changes, SQL KPI queries as the production path with pandas parity tests, Power BI-ready star-schema CSVs + DAX definitions (no .pbix built or claimed), and a seasonal-naive t−52 weekly benchmark backtested on the final 52 complete weeks — worse than naive t−1 at both hotels (MAPE Resort 11.6% vs 9.4%, City 18.2% vs 9.9%), labelled not-a-model. pytest 42/42, coverage 79.67%; black/ruff/mypy clean; orchestrator validate 11/11; offline rebuild byte-identical from the committed slim gzip parts. Committed `data/` 1,667,920 bytes (largest file 655,550 bytes); raw `hotels.csv` git-ignored by exact path and deleted before validate — no orchestrator exemption needed for Day 34.

## 2026-12-10 — Day 33: Weather Impact on Business Sales

- NOAA NCEI nClimDiv v1.0.0 state monthly tmax + precipitation (vintage 20261207, accessed 2026-12-10) + U.S. Census retail sales via FRED: national RSXFS (Advance Monthly Retail Trade Survey, seasonally adjusted, 1992-01 – 2026-10, 418 obs.) and California MSRS (experimental, YoY % only, 2019-01 – 2026-08, 92 obs.). Joined pairs: national 417 months (1992-02 – 2026-10), California 92 months. Null result on both pairs — the signal bar (|r| ≥ 0.3 AND 95% CI excludes 0, ex-pandemic) is not cleared by either: national tmax anomaly vs RSXFS MoM % r = 0.08 [−0.01, 0.18], n = 393 ex-pandemic; pcpn −0.04 [−0.14, 0.06]; California tmax YoY change vs MSRS YoY % r = 0.01 [−0.23, 0.25], n = 68; pcpn YoY −0.07 [−0.30, 0.17]. Secondary hints: CA pcpn anomaly −0.36 [−0.55, −0.13]; clothing (448) 0.27 [0.04, 0.48]; CA cold months −1.65 pp [−3.29, −0.02], n = 14; placebo national pcpn lag +2 r = 0.11 [0.01, 0.21]. Seasonal-naive baseline loses to no-change nationally (MAE 1.13 pp vs 0.81 pp). Decision chart (two panels, signal bar, null verdicts) + weather-sales impact notebook delivered. pytest 38/38, coverage 66.67%; black/ruff/mypy clean; orchestrator validate 11/11. Data: NOAA NCEI nClimDiv (public domain, CC0-1.0) and U.S. Census Bureau via FRED. No orchestrator exemption needed for Day 33 (nClimDiv cache git-ignored, committed data 241,661 bytes).

## 2026-12-09 — Day 32: Heatwave Risk Analyzer

- NOAA NCEI nClimDiv v1.0.0 county monthly maximum temperature (vintage 20261207, accessed 2026-12-09) + CDC/ATSDR SVI 2022, joined on 5-digit FIPS: 3,098 CONUS counties. Yuma County, AZ highest risk (HRI 0.9420 — exposure 0.8862, SVI rank 0.9978, summer mean 105.49 °F); Imperial, CA second (0.9206) and hottest summer (106.15 °F). Top 20: 15 TX, 2 AZ, 2 CA, 1 NM. 620 counties Very-high tier; 515 (16.6%) high–high, 1,030 mild-but-vulnerable, 143 hot-but-resilient; exposure–vulnerability r = 0.469. CONUS summers warmed +0.42 °F/decade (1995: 85.58 °F → 2024: 86.47 °F); mean anomaly vs 1961–1990 +0.75 °F; 2,837 of 3,098 counties warming. Very-high tier averages 91.20 °F summers vs 81.76 °F Very-low (gap 9.44 °F); socioeconomic (0.8527) and minority status (0.8317) dominate its vulnerability; top-20 counties average 81.90% minority residents vs 24.90% overall. Arizona highest state mean HRI (0.7414), North Dakota lowest (0.2561). Map draws 3,097/3,098 counties — Oglala Lakota County, SD (46102) has no polygon in the GeoJSON. Hot-months count is a monthly-mean proxy, not a count of days ≥ 90 °F. HRI = 0.5 × Exposure + 0.5 × RPL_THEMES; index reproduces exactly from the published CSVs (max difference 0.0). pytest 41/41, coverage 69.39%; black/ruff/mypy clean; orchestrator validate 11/11. Data: NOAA NCEI nClimDiv (public domain, CC0-1.0) and CDC/ATSDR SVI 2022. Day 32 data-size exemption added to agents/orchestrator.py (raw nClimDiv + GeoJSON are a git-ignored local build cache; committed summer_tmax_annual.csv is 1,740,556 bytes; remaining committed data ~1.0 MB).

## 2026-12-08 — Day 31: Air Quality Intelligence Dashboard

- EPA AirData daily PM2.5 (2023–2024, accessed 2026-12-08): 847,162 + 740,924 rows downloaded, 8,062 observed site-days across 12 California sites. Bakersfield dirtiest (annual mean PM2.5 13.34 µg/m³, mean AQI 55.07), Oakland cleanest (6.27 µg/m³, mean AQI 32.41) — gap 7.07 µg/m³ / 22.7 AQI points; pooled mean PM2.5 9.97 µg/m³, mean AQI 45.7. 2,200 days (27.3%) above 12.0 µg/m³, 84 above 35.0 µg/m³, 77 USG-or-worse; worst day Rubidoux 2023-07-05 (73.4 µg/m³, AQI 164). December worst month both years (2023: 15.10; 2024: 18.74 µg/m³); winter-vs-summer gap only 1.58 µg/m³. San Bernardino coverage 31.74% (232/731 days); 849 partial days (10.5%). File AQI on 7,939 rows, computed on 123; cross-check 100.0% with the EPA 2024 revised breakpoints (the plan's pre-2024 table matches only 1.25%). Riverside's slot uses the same-county Rubidoux monitor. Naive seasonal baseline labelled as a baseline, not a forecast; SQL scorecard agrees with pandas within tolerance; GIS site map delivered. pytest 64/64, coverage 67.56%; black/ruff/mypy clean; orchestrator validate 11/11. Data: US EPA AirData, public-domain US federal data. Day 31 ZIP exemption added to agents/orchestrator.py (raw EPA ZIPs are a git-ignored local build cache; committed data 1,838 KB).

## 2026-12-07 — Day 30: Public Transportation Delay Analyzer

- Live MBTA V3 API morning snapshot (2026-12-07, ~09:00–12:00 EST; 3 snapshots ~20 min apart, deduped by prediction id): 4,383 predictions fetched, 2,593 joined, 2,231 with a computable delay (join rate 86.04%). Orange most reliable (98.56% on time, 892/905, mean +0.93 min, score 93.80); Red least (2.01% on time, mean +40.09 min, median +40.32 min, score 1.00) — 98.0% of Red trips >5 min late; overall on-time 48.27%, mean delay +16.78 min. Worst stops all Red Line (Broadway +42.0 min, n=23); best stops run 1.5–3.8 min early (Mattapan −3.8, n=8). Delay peaks 08:00 (+42.10 min, 0.00% on time) and eases to +0.56 min by 11:00 (100% on time, n=30). Naive route×hour baseline labelled as a same-sample baseline, not a forecast; SQL scorecard agrees with pandas within tolerance; GIS stop map delivered. Green lines (249 rows) have no computable delay (ADDED trips). pytest 29/29, coverage 60.69%; black/ruff/mypy clean; orchestrator validate 11/11. Data: MBTA V3 API, © MBTA / MassDOT, used under the MassDOT Developers License Agreement.


## 2026-12-06 — Day 29: Road Accident Risk Dashboard

- Live NYPD crash data (Socrata `h9gi-nx95`), 2025-12-03 → 2026-12-02: 84,509 crashes, 50,388 injured, 223 killed; 905 grid cells, 46 hotspots (z ≥ 2.0 and ≥ 5 crashes). Top cell W 42 ST (514 crashes, z = 4.96, 267 injured, 0 killed in the cell); incident summaries carry per-cell injured/killed. Peak hour 16:00 (5,243), peak day Friday (13,036); top factor Driver Inattention/Distraction (11.31%) with 62.65% "unknown factor" (52,621 `Does Not Apply` + 324 blank `factor_1`). Top street BELT PARKWAY (Brooklyn) 976 crashes, 877 injured, 4 killed; Brooklyn 26,953 (31.89%). pytest 49/49, coverage 56.31%; black/ruff/mypy clean; orchestrator validate 11/11. Fetch: 183 two-daychunks (the plan's `$order` paging times out on this endpoint; see the day's `data/README.md`).

## 2026-12-05 — Day 28: Taxi Demand Hotspot Prediction

- NYC TLC yellow-taxi Trip Record Data, September 2026 (accessed 2026-12-05; October 2026 not yet published, HTTP 403): 3,870,742 pickups kept (3,876,044 loaded; 22 outside-September spillover rows dropped, 5,280 rows in zones 264/265 excluded from ranking), 100,653 non-zero zone-hours across 259 zones with pickups. Top zone Upper East Side South (237) 172,832 pickups; top-10 share 33.1%, Manhattan 87.4%; busiest zone-hour East Village (79) Sep 13 01:00, 794 pickups. Hotspots (z-score ≥ 2.0 and pickups ≥ 50): 1,410 of 189,360 zone-hours (0.74%). Forecast backtest, held-out week Sep 24–30 (n = 168 h): citywide MAE hour-of-week profile 493.6558 vs seasonal naive 557.3869 vs flat-mean 2,455.2484; profile beats seasonal naive in 15 of 21 series. 5 canonical SQL queries verified against the CSVs; panel stored in SQLite. pytest 50/50, coverage 41.54%, orchestrator validate 11/11.

- Named-file exemption (optimizer decision D1, Days 4/6 precedent): `data/processed/zone_hour.csv` (4,739,417 bytes) and `data/processed/taxi_hotspots.sqlite` (7,536,640 bytes) are exempt from the per-file cap and the day total in `agents/orchestrator.py`, scoped to Day 28 only (data/ true total 12,690,749 bytes; no rows dropped). The validator is not weakened globally; the validate detail line still prints the true total. The exemption ships with this day — CI runs the repo's `orchestrator.py`, so pushing the day folder without it would fail validate on Day 28.

## 2026-12-04 — Day 27: Education Inequality Dashboard

- Urban Institute Education Data Portal (NCES CCD finance / enrolment / EDFacts grad-rates + Census SAIPE), 6 states × 2015–2019, 10,659 district-years, 2,364 districts, 28 state-years (TX 2019 and WY 2016 return 0 grad-rate rows in the source): within-state-year demeaned Pearson r = −0.109 (pooled −0.17); cohort-weighted OLS funding coefficient −0.144 pp per $1,000 (95% CI −0.238 to −0.051, p = 0.0025, R² = 0.41), observational not causal; Q5–Q1 cohort-weighted graduation gap −4.6 pp (district-mean −3.3 pp, 95% CI −3.8 to −2.8); low-poverty 93.5% vs high-poverty 84.3%; mean econ gap +4.3 pp (n = 7,082), mean race gap +8.5 pp (n = 4,171). Classifiers (train 2015–2018, test 2019, n = 1,369): logistic regression full AUC 0.706 vs funding-only 0.529, decision tree full 0.726 vs funding-only 0.546; fairness (LR full) parity 0.9671 / equal opportunity 0.9617. 5 canonical SQL queries verified against the CSV summaries; panel stored integer-scaled in SQLite. pytest 50/50, coverage 71.51%, orchestrator validate 11/11.

## 2026-12-03 — Day 26: Student Dropout Risk Explorer

- UCI dropout dataset (4,424 students, 32.12% dropout): semester-1 approval and tuition status are the strongest signals (79.4% and 86.6% dropout); logistic regression full AUC 0.929, dropout F1 0.821; high-risk band flags 1,221 students (27.60%) with 88.12% observed dropout; fairness gaps largest for tuition (parity 0.721). Ethics and limitations sheet included as a first-class deliverable. pytest 55/55, coverage 80.27%. CI rebuild checks now tolerance-based for at_risk.csv (1e-6) and content-based for students.sqlite after byte-exact flakes on the CI runner.

## 2026-12-02 — Day 25: Student Performance Analytics

- UCI Student Performance dataset (Cortez & Silva, 2008; DOI 10.24432/C5TG7T, downloaded 2026-12-02): 1,044 subject-records from 662 students (366 distinct in both files, 382 merged rows), two Portuguese secondary schools, 2005–2006. Pass 77.97% (Mathematics 67.09%, Portuguese 84.59%); mean G3 10.42 / 11.91 / 11.34. G2–G3 r = +0.91, G1–G3 r = +0.81; absences–G3 r = −0.05 (p = 0.14, not significant). Past failures strongest behavioural signal (0 failures 12.06 vs 3 failures 6.80; ANOVA F = 68.43, eta² = 0.165). 53 students (5.1%) scored G3 = 0; fail rate 22.03% with them, 17.86% without. At-risk rule flags 258 (24.71%), 28 still pass. Classifiers (pre-final variables only): logistic regression AUC 0.972, decision tree AUC 0.970; G1-only AUC 0.929 / 0.911. OLS R² = 0.835. pytest 51/51, coverage 81.11%, orchestrator validate 11/11.

## 2026-12-01 — Day 24: Software Adoption Trend Dashboard

- GitHub REST API (17 items: 9 languages + 8 frameworks, fetched 2026-12-01; 34 core + 51 search calls, all HTTP 200): new-repo creation flow 2025 totals 23,540,867 (languages) and 152,211 (frameworks); TypeScript +99.9% YoY (CAGR +65.8%), momentum 78.4; Flask +44.7% YoY; React momentum 74.4; k-means k=3 silhouette 0.2387 (weakly separated); clusters High-volume incumbents / Fast risers / Steady niche; issues per 1k stars 0.1 (Flask) to 460.4 (dotnet/runtime); Vue flagship stale at 782 days (legacy Vue 2 repo, topic count a lower bound). pytest 65/65, coverage 57.50%, orchestrator validate 11/11.

## 2026-11-30 — Day 23: AI-Powered Bug Report Classifier

- GitHub REST API (9 flagship repos, fetched 2026-11-30; 45 core calls, all HTTP 200): 680 labeled issues kept; final classes bug (323) vs feature (46) after the ≥25-example rule (dropped performance 13, documentation 13, question 6). TF-IDF + logistic regression: accuracy 0.919, macro-F1 0.790; bug F1 0.955, feature F1 0.625; confusion 63/2/4/5. 5-fold CV 0.9458 ± 0.0127 vs majority baseline 0.468. Max calibration gap 0.228; 31.1% of test predictions at ≥0.80 confidence, none below 0.50. Rule-based team suggestion covers 55.3% (204/369). pytest 24/24, coverage 59.02%.

## 2026-11-29 — Day 22: GitHub Open-Source Trends Analyzer

- GitHub REST API (10 flagship repos, fetched 2026-11-29; 50 core + 50 search calls, all HTTP 200): maintenance-momentum composite (fixed-weight formula 0.30/0.25/0.25/0.20, always with all four sub-scores) tops out at rust-lang/rust 95.3, nodejs/node 95.1, vercel/next.js 94.4; react/react has the most stars (252,931) but ranks 9th (73.0) and tensorflow/tensorflow last (61.2) with 1 stable release in 12 months. Total stars 1,438,725; 258 stable releases in 12 months; mean lifetime issue closure rate 0.9179. Median days to close is a thin-sample estimate (n=0–8 closed non-PR issues in the newest 100). pytest 25/25, coverage 63.97%.

## 2026-11-28 — Day 21: Company Financial Health Analyzer

- SEC EDGAR 10-K filings (46 company-years, FY2019 to the latest filed year): NVIDIA revenue 18.4x since FY2019 (USD 11.7B → USD 215.9B, 51.6% CAGR); net margins NVIDIA 55.6%, Microsoft 40.3%, Walmart 3.1%; Altman Z′ (book-equity variant) Safe for NVIDIA (5.26) and Walmart (3.28), Grey zone for Apple (2.59), Microsoft (2.06), Amazon (1.87); J&J not classifiable (no operating-income tag). Long-term debt/equity below 0.7x for all six. pytest 35/35, coverage 75.47%.

## 2026-11-27 — Day 20: Inflation & Cost of Living Dashboard

- BLS consumer prices via FRED (248 months, Mar 2006 – Oct 2026): headline CPI +69.0% since Mar 2006 (199.70 → 337.48); the fixed $100 basket now costs $168.99 and $1 is worth $0.30; inflation peaked at 8.98% YoY (Jun 2022), latest readable YoY 3.72% (Sep 2026) — Oct 2026 YoY undefined, BLS published no Oct 2025 CPI (2025 lapse in appropriations). Housing +80.0%, food +79.4%, medical care +79.1% vs apparel +15.0%; energy +20.4% YoY (Sep 2026). Real hourly pay +12.2% in twenty years ($10.04 → $11.26) and −0.54% YoY in Sep 2026. pytest 41/41, coverage 64.88%.

## 2026-11-26 — Day 19: Credit Card Fraud Detection

- ULB / Worldline credit-card transactions via the Hugging Face mirror (284,807 rows, 492 frauds, 0.1727%): random forest PR-AUC 0.824 beats logistic regression 0.700, while logistic regression wins ROC-AUC (0.968 vs 0.944); at threshold 0.50 the forest is precise but leaky (precision 0.972, recall 0.703) and logistic regression catches more fraud (recall 0.878) at 1,806 false alarms. Cost-optimal threshold 0.10 for the forest: $785.58 per 10,000 transactions (precision 0.765, recall 0.838). The majority baseline is 99.83% accurate and catches nothing. pytest 33/33, coverage 64.50%.

## 2026-11-25 — Day 18: Agricultural Commodity Price Analyzer

- IMF benchmark prices via FRED (417 monthly observations per commodity,
  1992–2026): seasonality peaks in May–June (maize 1.037, wheat 1.031,
  soybeans 1.042); worst drawdowns wheat −69.65%, maize −63.21%; 76 shock
  months; annual weather/drought join finds no significant association
  (all p > 0.46, regression R² = 0.016). Holt-Winters maize forecast
  backtest RMSE $23.38/t vs $41.74/t seasonal-naïve. pytest 31/31,
  coverage 33.33%.

## 2026-11-24 — Day 17: Drought Impact Analyzer

- US Drought Monitor REST API (1,357 weekly DSCI rows/state, 5,226
  county-years, 201 counties): growing-season DSCI vs detrended maize
  yield r = −0.61, p = 0.0009; 2012 worst drought year (DSCI 200.4, yield
  2.24 t/ha below trend); Davis County, IA hardest-hit (12.7% mean D2+).
  Rain totals alone do not explain yield (r = +0.27, p = 0.18). AR(1)
  2026 DSCI forecast 50.2 (interval 1.8–98.5). pytest 34/34, coverage
  51.24%.

## 2026-11-23 — Day 16: Crop Yield Prediction

- Maize yields (FAO via Our World in Data) with Open-Meteo ERA5
  weather; the 2024 yield was hand-validated at 11.253324 t/ha
  (diff 0.0). pytest 21/21, coverage 47.58%; orchestrator validate
  11/11; CI runs #155 and #156 green.

## 2026-11-22 — Day 15: Political News Coverage Analyzer

- Live RSS corpus, 2026-11-08–2026-11-22, title + description text
  only: 75 articles (NYT 10, Fox News 24, NPR 10, BBC News 31; WSJ
  and CNN 0 — their feeds served only items outside the window, WSJ
  20 from Jan 2025, CNN 46 from Apr 2023). Topics: Other 42.7%
  (32/75), Technology & AI 22.7% (17), Elections & campaigns 9.3%
  (7); largest cell BBC News × Other 61.2903% (19/31, Wilson CI
  [43.8238, 76.2671], hand-validated diff 0.0000 pp). Mean VADER
  compound NYT −0.046, Fox −0.127, NPR −0.240, BBC +0.048, all 95%
  CIs including 0. No difference beyond chance: topic × outlet
  χ²=31.94, df=27, p=0.234 (collapsed p=0.091, permutation
  p=0.2214); Kruskal-Wallis H=2.09, p=0.553; pairwise Bonferroni p
  all 1.000. Sample review agreement 55.0% (11/20) — a disclosed
  limitation of the frozen dictionary. Sentiment is language tone
  only, never factual bias. pytest 38/38, coverage 56.35%;
  orchestrator validate 11/11; CI run #119 green.

## 2026-11-21 — Day 14: Voter Turnout Analytics

- UF Election Lab (Michael McDonald) state-level VEP turnout,
  1980–2024 general elections, CC BY 4.0: 2024 national VEP turnout
  64.30% (−1.69 pp vs 2020); 2022 midterm 46.12% (−3.93 pp vs
  2018). Highest 2024 state Wisconsin 76.66%, lowest Hawaii 50.26%;
  7 states up vs 2020, 44 down (median −1.68 pp). Presidential-year
  national range 55.28% (2000)–65.99% (2020); midterm range 36.61%
  (2014)–50.05% (2018). Noncitizen share vs turnout r = −0.07,
  p = 0.639 (no clear association); ineligible-felon share
  r = −0.40, p = 0.003 (association only, never causal). 5 outliers
  flagged, all retained. Descriptive only — no predictive model, per
  Victor's 2026-11-20 decision. pytest 31/31, coverage 65.20%;
  orchestrator validate 11/11; CI run #113 green.

## 2026-11-20 — Day 13: Election Campaign Finance Tracker

- FEC 2024 cycle, as filed: candidates raised $6,503.1M and spent
  $6,728.3M (4,376 with totals; median $814; 2,116 raised $0).
  Harris and Biden each report $1,175.2M (18.07%) and share
  principal committee C00703975, so the total counts their shared
  ~$1.18B twice. Individuals gave $3,734.5M (59.4%) of the
  $6,286.0M raised by the 2,259 candidates with a published split,
  32.8% of it small-dollar. Non-candidate committees raised
  $22,724.6M, led by ActBlue at $3,821.2M (16.8%). PA leads the
  state table at $2,525.2M (38.8%) — the Biden/Harris HQ effect.
  Median burn rate 0.997. Read the $1,373.5M cash total with care:
  $775.8M (56.5%) is one filing, Norris (P40010415), which fails
  the cash identity; excluding it, candidate cash is $597.7M.
  Gambert disbursed $220.5M on $0 receipts. Both reported as filed,
  never altered. pytest 32/32, coverage 51.82%; orchestrator
  validate 11/11; CI run #108 green.

## 2026-11-18 — Day 12: Customer Segmentation Engine

- RFM + KMeans (k = 2, silhouette 0.4330) on UCI Online Retail: Champions
  1,661 (38.3%) drive 84.9% of attributed revenue (£7,436,335.44);
  Hibernating 2,673 (61.7%) hold 15.1%. pytest 28/28.

## 2026-11-15 — Day 11: Inventory Demand Forecast

- 4-week forecast for the top-20 SKUs (69,194 units) with reorder totals
  (97,314 units); moving average wins overall (WAPE 44.16%). pytest 28/28.

## 2026-11-14 — Day 10: Retail Sales Intelligence Dashboard

- UCI Online Retail, £10,283,243.98 revenue hand-validated; top 222
  customers (5.12%) drive 47.94% of identified revenue. pytest 31/31.

## 2026-11-13 — Day 9: Healthcare Resource Demand Forecast

- Holt-Winters 8-week forecast of respiratory ED visits, 3.03% → 13.87%
  (severe-season scenario at the top end); RMSE 0.4693 vs 0.8244 baseline.
  pytest 39/39.

## 2026-11-12 — Day 8: Hospital Readmission Risk Model

- UCI Diabetes 130-US Hospitals, 101,766 encounters; HistGradientBoosting
  ROC-AUC 0.6761 vs logistic 0.6612. Honest limit: ~1% sensitivity at the
  0.5 cutoff — a triage signal, not a decision-maker. pytest 42/42.

## 2026-11-11 — Day 7: Disease Prevalence Dashboard

- Real CDC PLACES county data; diabetes 12.05% (2023), West Virginia
  highest across the board. pytest 23/23.

## 2026-11-10 — Day 6: Viral Content Trend Explorer

- 472 videos / 406 channels, live YouTube Data API; AI & ML accelerating
  +6.36 pp, Python fading −8.05 pp. Truncation caveat documented (each
  query window returned exactly 50 videos). pytest 22/22.

## 2026-11-09 — Day 5: Social Media Sentiment Analyzer

- 1,462 comments classified with our own rule-based lexicon; validation
  accuracy 0.617, macro-F1 0.613 (disclosed as a limitation). pytest 15/15.

## 2026-11-08 — Day 4: YouTube Video Performance Analyzer

- 244 videos / 143 channels, live YouTube Data API v3; median 611
  views/day; AI & ML and 15–30 min videos strongest. pytest 15/15.

## 2026-11-07 — Day 3: Crypto Market Anomaly Detector

- 54 flagged days (baseline rules + Isolation Forest); union recall 1.000,
  precision 0.974. Forest misses volume surges — disclosed blind spot.
  pytest 25/25.

## 2026-11-06 — Day 2: Crypto Risk & Volatility Analyzer

- VaR/CVaR, Sharpe/Sortino, drawdowns for BTC/ETH/SOL; BTC–ETH
  correlation 0.908. pytest 21/21.

## 2026-11-05 — Day 1: Crypto Market Intelligence Dashboard

- First project: BTC/ETH/SOL daily returns, volatility, drawdown, volume,
  correlation over 366 days (1,098 rows, live CoinGecko). pytest 14/14
  (7 at first build, 14 after the Stage 2 audit fix). Repo created;
  single consolidated CI workflow; "Powered by CoinGecko" attribution;
  raw JSONs kept as the provenance record.
