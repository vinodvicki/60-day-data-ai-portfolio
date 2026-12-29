# Day 52 — Methods and caveats

## Cohort and cleaning

Online Retail II (UCI 502, Chen 2012, DOI 10.24432/C5CG6D, CC BY 4.0).
Only sheet `Year 2009-2010` with `InvoiceDate < 2010-12-01`: the
`Year 2010-2011` sheet is essentially the Days 10-12 transactions
(UCI 352), and the disjoint cohort keeps zero transaction overlap at
the cost of sparser history. The workbook is downloaded whole (UCI
ships one file), SHA-256 verified for zip and xlsx, gitignored at
45.6 MB; sheet 2 rows are counted for provenance and never read into
the cohort.

Cleaning, in locked order (counts in `data/processed/data_quality.csv`):
date cut (525,461 -> 502,938), exact duplicates dropped (496,394),
cancellation invoices dropped (486,541), Quantity > 0 (484,484),
Price > 0 (483,034), Customer ID present (386,732), product stock
codes only — code starts with a digit (385,427 lines, 4,239 customers,
3,998 items, 18,192 invoices). Cancellations are excluded, never
negative feedback: there is no link field to the original purchase and
a cancelled wholesale order is not evidence of dislike. Interaction =
distinct (customer, invoice, stock code) basket lines (379,756).
Quantity/price are not preference strength (bulk wholesale) and are
not in the extract; repeat count per customer-item (distinct invoices)
is used only as ALS confidence.

Plan-vs-measured differences, recorded openly: plan expected 391,850
lines and 1,832 eligible test customers; measured 385,427 lines (the
6,423 difference is the exact-duplicate step) and 1,742 eligible under
the bounded test window. Customers/items/invoices match the plan
exactly.

## Temporal protocol

Random user-item splits are banned (future leakage). Validation: train
`InvoiceDate < 2010-08-01`, relevant = distinct items in the first
basket in [2010-08-01, 2010-10-01), eligible = train history plus a
first basket in the window (1,282). Test: train `< 2010-10-01`, window
[2010-10-01, 2010-12-01), eligible 1,742, evaluated once after locking.
Candidate pool = train-window items. Primary slice includes repeats
(30.41% of relevant test items are repeats; excluding owned items
would make them unreachable). Secondary new-item slice: relevant =
items not in train history, owned excluded from candidates, customers
with zero new relevant items excluded and counted (1,622 eligible).
The two slices are never mixed in one number.

Metrics per customer, macro-averaged, K in {5, 10}: Precision@K
(primary), Recall@K (ceiling: mean relevant basket 25.09 items, so
Recall@10 cannot approach 1), NDCG@K (binary relevance), HitRate@K,
catalog coverage@K. Headline test differences vs popularity use
customer-level paired bootstrap, 1,000 resamples, seed 42. Segments by
train baskets (1 / 2-3 / 4+).

## Models (own code, numpy/scipy/sklearn only)

- **Popularity**: rank by distinct train customers per item, ties by
  stock code. Fixed, untuned, reported first.
- **Item-item CF**: cosine over binary customer-item vectors with
  co-occurrence shrinkage `sim' = sim * cooc / (cooc + beta)`, top-50
  neighbours stored sparse, similarity computed in 256-item blocks.
  Customer score = sum of similarities from their train items using
  the top `n_neighbours`. Tuned on validation: beta in {0, 25, 100} x
  n_neighbours in {10, 20, 50}; locked beta=25, n=10.
- **Implicit ALS** (Hu-Koren-Volinsky, from scratch): preference 1 for
  observed pairs, confidence `c = 1 + alpha * min(invoice_count, 5)`,
  alternating ridge solves with the Gram trick, 10 iterations, item
  factors init N(0, 0.01) seed 42. Four pre-registered configs; locked
  f=32, alpha=5, lambda=0.1. No runtime-ladder step was needed; the
  labelled SVD fallback was not triggered (validation P@10 > 0, factors
  finite).
- **TF-IDF content** (cold-start/ablation, not a headline model):
  modal description per stock code from the train window only (ties
  lexicographic), word n-grams 1-2, min_df=2, max_features=5000,
  sublinear TF. Related items = cosine top-10. Description counts are
  quarterly, so validation-window descriptions use quarters up to
  2010Q2 only (2010Q3 spans the 2010-08-01 cutoff and would leak);
  test-train descriptions use up to 2010Q3, entirely before
  2010-10-01.

Selection: validation P@10 primary slice, tie-break validation NDCG@10
then simpler config. Every config is in `validation_tuning.csv`;
`model_meta.csv` records the locked configs and that selection used
validation only.

## Leakage audit

Similarity matrices, popularity counts, ALS factors, catalogue, modal
descriptions and TF-IDF vocabulary are computed from the train window
only, for both cutoffs. Tests assert max train date < cutoff, extract
max date < 2010-12-01, a post-cutoff-only item never enters the train
catalogue, and a post-cutoff description token never enters the TF-IDF
vocabulary. Demo recommendations come from the test-train-fitted
models only; there is no full-period refit anywhere.

## Cold start

Test window: 701 cold customers (28.69% of 2,443 window customers)
have no train history — counted, excluded from eligible metrics,
served train-popularity top-10. Unseen relevant items: 1,793 instances
(4.10%), 139 distinct — unreachable, reported as a recall ceiling.
New-item path is TF-IDF neighbours from description; catalogue items
with empty modal description: 0; TF-IDF coverage 0.999739.

## Limitations

Wholesale gift-ware, one UK retailer, 2009-2010, identified customers
only (107,927 of 525,461 sheet lines lack a customer ID before
cleaning). Purchase is not preference: no ratings, clicks, views,
exposure, stock-outs or returns reasons; unpurchased is not disliked.
Offline P@k is not online uplift — no A/B test, position bias or
revenue claim is possible, and Oct-Nov pre-Christmas seasonality
inflates popularity in the test window. A real deployment would need
exposure logging, online A/B testing, freshness handling, stock
awareness and a serving path for genuinely new customers/items beyond
the popularity/TF-IDF fallbacks shown here.

## Attribution

Chen, D. (2012). Online Retail II [Dataset]. UCI Machine Learning
Repository. https://doi.org/10.24432/C5CG6D — CC BY 4.0 (data licence;
code MIT).
