# Day 52 — E-commerce Product Recommendation Engine

> **60-Day Data Analytics + AI Portfolio, Day 52.** Next-basket
> recommendation for identified wholesale customers: popularity baseline
> vs item-item collaborative filtering vs own-code implicit-feedback ALS,
> with temporal offline validation and precision@k first. The item-item
> model also powers a related-items demo; description TF-IDF covers new
> items.

![Dashboard](screenshots/dashboard.png)

## Caveats, front and centre

- **Wholesale, not consumer retail.** One UK non-store gift-ware
  retailer; many customers are wholesalers and baskets are large
  (median 16 distinct items per invoice). This is next-basket reorder
  prediction, not storefront browsing recommendation.
- **Purchase is not preference.** No ratings, clicks, views, exposure,
  stock-outs or returns reasons. Unpurchased does not mean disliked;
  items never shown could never be bought. Reorders are restocking,
  not discovery — hence the separate new-item slice below.
- **Offline precision@k is not online uplift.** No A/B test, no
  position bias, no revenue claim. The Oct-Nov 2010 test window is
  pre-Christmas gift-ware seasonality, which inflates popularity; that
  confound applies to every test number here.
- **Identified customers only** (anonymous lines dropped), one retailer,
  2009-2010 data — not current, not generalisable to modern e-commerce.
  Not a production recommender.
- **Cohort restriction (disclosed).** Only sheet `Year 2009-2010` with
  `InvoiceDate < 2010-12-01` is used, so **zero transactions overlap
  Days 10-12**, which used the 2010-2011 year (UCI 352). The cost is
  sparser history (~8 months of train data) and likely lower absolute
  precision@k than a full two-year build.

## Dataset

Online Retail II (UCI 502, Chen 2012, DOI
[10.24432/C5CG6D](https://doi.org/10.24432/C5CG6D), **CC BY 4.0** data
licence; code is MIT — see [`LICENSE`](LICENSE)), downloaded 2026-12-29
from `https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip`
and SHA-256 verified (zip `572e3627...e67bfb`, xlsx `bcbe73b3...2e980`;
full hashes in [`data/data_source.json`](data/data_source.json)). The
45.6 MB workbook is gitignored; committed quarterly `csv.gz` files are a
derived extract (offline cache), not the raw workbook — see
[`data/README.md`](data/README.md).

Cleaned cohort: **385,427 lines, 4,239 customers, 3,998 items, 18,192
invoices, 379,756 distinct customer-invoice-item basket lines**
(2009-12-01 to 2010-11-30). The plan's expected line count was 391,850;
the 6,423-line difference is the locked exact-duplicate removal step —
customers, items and invoices match the plan exactly. Cancellations are
excluded, never treated as negative feedback. Quantity and price are not
preference strength (wholesale bulk) and are not carried into the
extract.

![Basket and popularity](outputs/charts/01_basket_and_popularity_concentration.png)

## Method in one paragraph

Global temporal cutoffs, no random split. **Validation**: train before
2010-08-01, relevant set = distinct items in each customer's first
basket in [2010-08-01, 2010-10-01); 1,282 eligible customers. All tuning
used validation P@10 (primary slice, repeats included) only: item-item
CF grid beta x neighbours (9 configs) and ALS grid (4 configs), every
config recorded in `data/processed/validation_tuning.csv`. Locked:
item-item **beta=25, n_neighbours=10** (validation P@10 0.197660) and ALS
**factors=32, alpha=5, lambda=0.1** (validation P@10 0.198050), vs
popularity 0.094852. **Test**: locked configs refit on train before
2010-10-01 and evaluated once on first baskets in
[2010-10-01, 2010-12-01); **1,742 eligible customers** (plan expected
1,832; 1,742 is the measured count under the bounded-window protocol),
mean relevant basket 25.09 items (median 19), 30.41% repeats, 4.10%
unseen in train. Candidate pool = train-window items. Primary slice
includes repeats; secondary new-item slice excludes owned items from
candidates and counts only new relevant items (1,622 eligible). The
Streamlit demo serves the test-train-fitted models, labelled with the
2010-10-01 fit cutoff — no full-period refit.

## Key findings (test, temporal holdout)

![Model comparison](outputs/charts/02_model_comparison_precision_at_k.png)

- **Personalisation clearly beats popularity on the primary slice.**
  Test P@10: popularity **0.075832**, item-item CF **0.152985**, ALS
  **0.162629**. P@5: 0.094948 / 0.173594 / 0.188289. NDCG@10: 0.092850 /
  0.175012 / 0.197128. Recall@10: 0.039135 / 0.087286 / 0.112333 (low
  recall is arithmetic: mean relevant basket is 25.09 items, so
  Recall@10 is capped near 0.40). HitRate@10: 0.481630 / 0.600459 /
  0.668197.
- **The gap is not noise.** Paired customer-level bootstrap (1,000
  resamples, seed 42) P@10 difference vs popularity: item-item
  +0.077153, 95% CI [0.070149, 0.085077]; ALS +0.086797, 95% CI
  [0.079964, 0.094835]. NDCG@10 differences: +0.082162 [0.074097,
  0.091579] and +0.104278 [0.094609, 0.114778].
- **Discovery is harder, and item-item CF leads there.** New-item slice
  P@10: popularity 0.029038, item-item **0.060296**, ALS 0.055179
  (NDCG@10 0.033861 / 0.075046 / 0.066794). ALS wins overall largely by
  predicting reorders; for genuinely new items CF is ahead.
- **Popularity is a serious baseline, then collapses on coverage.** The
  top item (`85123A` WHITE HANGING HEART T-LIGHT HOLDER) was bought by
  952 of 3,538 test-train customers (26.91%); top-10 items cover 2.93%
  of customer-item pairs, top-100 17.18%. But popularity
  catalog coverage@10 is 0.002607 (10 items for everyone) vs 0.225756
  (item-item) and 0.225235 (ALS).
- **Personalisation helps even with one train basket.** P@10 by history
  segment (1 basket n=425 / 2-3 n=535 / 4+ n=782): popularity 0.061882 /
  0.073645 / 0.084910; item-item 0.126353 / 0.156262 / 0.165217; ALS
  0.148235 / 0.164860 / 0.168926. Near-cold customers are not left with
  the best-seller list as their only option.
- **Cold start is large and counted.** 701 of 2,443 test-window
  customers (28.69%) have no train history — excluded from eligible
  metrics, served the train-popularity top-10 in the demo. 1,793
  relevant item instances (4.10%, 139 distinct items) never appear in
  train and are unreachable by every model, capping recall.
- **Related items: CF and TF-IDF mostly disagree.** Mean Jaccard@10
  between CF and description TF-IDF neighbours over the top-50 popular
  items is 0.209 (median 0.111). For `85123A`, both rank `21733` RED
  HANGING HEART T-LIGHT HOLDER first, but CF then surfaces co-bought
  heart/wicker decor while TF-IDF stays literal (other t-light
  holders). TF-IDF is the usable path for a new item with only a
  description; CF is the merchandising signal.

![Segments](outputs/charts/03_performance_by_history_segment.png)
![Coverage](outputs/charts/04_coverage_vs_precision.png)
![Composition](outputs/charts/05_relevant_basket_composition_and_cold_start.png)

Full Q1-Q4 answers: [`outputs/insights_summary.md`](outputs/insights_summary.md).
Method and limitations: [`docs/methods_and_caveats.md`](docs/methods_and_caveats.md).

## How to run

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python src/data_pipeline.py --offline   # rebuild from committed extracts
.venv/bin/python src/make_charts.py
.venv/bin/python -m pytest --cov=src
.venv/bin/streamlit run src/app.py
```

`python src/data_pipeline.py` (no flag) re-downloads the workbook with
retry, verifies both SHA-256 hashes, and regenerates the extracts
byte-identically. Offline rebuild of all 13 processed tables is
byte-identical (hash-tested). No recsys library: item-item CF and
implicit ALS are original code on numpy/scipy/scikit-learn.

Tests: 26 passed, coverage 83.26% of `src/` (Streamlit `app.py` is
exercised by the smoke test/screenshot, not pytest — expected).

## Attribution

Chen, D. (2012). Online Retail II [Dataset]. UCI Machine Learning
Repository. https://doi.org/10.24432/C5CG6D — CC BY 4.0.
