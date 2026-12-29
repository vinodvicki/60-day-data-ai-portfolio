# Day 52 — Insights summary

All numbers from `data/processed/*.csv`. Cohort: Online Retail II
(UCI 502) sheet `Year 2009-2010`, `InvoiceDate < 2010-12-01` only —
zero transaction overlap with Days 10-12. Wholesale reorder prediction,
offline validation only, Oct-Nov pre-Christmas seasonality in the test
window. Nothing here is an online-uplift or revenue claim.

## Q1 — How concentrated is demand, and how strong is popularity?

Baskets are wholesale-sized: distinct items per invoice mean 20.87,
median 16, p90 46, max 250; only 7.93% are single-item. Baskets per
customer median 2 (mean 4.29); items per customer median 38. Popularity
is concentrated at the head: top item `85123A` bought by 26.91% of
test-train customers; top-10 items cover 2.93% of customer-item pairs,
top-100 17.18%, top-500 50.94%. A pure popularity ranking is therefore
a real baseline: test P@10 0.075832, HitRate@10 0.481630 — nearly half
of eligible customers buy at least one of the global top-10 in their
next basket. Its weakness is coverage: catalog coverage@10 0.002607.

## Q2 — Do item-item CF and ALS beat popularity?

Yes on the primary (repeats-included) slice, by about 2x, with
bootstrap CIs far from zero. Test P@10 (n=1,742): popularity 0.075832,
item-item CF (beta=25, 10 neighbours) 0.152985, ALS (f=32, alpha=5,
lambda=0.1) 0.162629. Paired bootstrap P@10 differences vs popularity:
item-item +0.077153 [0.070149, 0.085077], ALS +0.086797 [0.079964,
0.094835]. NDCG@10 and Recall@10 rank the same way (ALS 0.197128 /
0.112333, item-item 0.175012 / 0.087286, popularity 0.092850 /
0.039135). On the new-item discovery slice (n=1,622) the order flips
between the personalised models: item-item P@10 0.060296 beats ALS
0.055179, both well above popularity 0.029038. Interpretation as a
hypothesis, not a deployment claim: ALS is the better reorder engine;
item-item CF is the better discovery/related-items engine. By history
segment, ALS leads at every length, including 1-basket customers
(P@10 0.148235 vs popularity 0.061882, n=425).

## Q3 — CF neighbours vs TF-IDF neighbours

Mean Jaccard@10 over the top-50 popular items is 0.209 (median 0.111,
range 0.000-0.818): the methods mostly surface different items. For
`85123A` WHITE HANGING HEART T-LIGHT HOLDER, CF neighbours are
co-bought decor (RED HANGING HEART T-LIGHT HOLDER, CREAM HEART CARD
HOLDER, HEART OF WICKER SMALL); TF-IDF neighbours are literal text
matches (HEART T-LIGHT HOLDER variants). Both are usable for different
jobs: CF for "customers also bought", TF-IDF for a new item that has a
description but no purchase history. TF-IDF catalogue coverage is
0.999739 of test-train items; no catalogue item has an empty modal
description.

## Q4 — Cold start and coverage

701 of 2,443 test-window customers (28.69%) are cold (no train
history): excluded from eligible metrics, served train-popularity
top-10. 4.10% of relevant items (1,793 instances, 139 distinct) are
unseen in train and unreachable — a hard recall ceiling for every
model. Personalisation widens coverage dramatically without losing
precision: coverage@10 0.225756 (item-item) and 0.225235 (ALS) vs
0.002607 (popularity) on the primary slice; on the new-item slice
0.210636 / 0.241137 vs 0.016684.

## Recommendations (hypotheses for a real deployment, not results)

- Serve ALS-style scoring for known repeat buyers' reorder lists and
  item-item CF for related-items/discovery surfaces; keep popularity
  only as the cold-customer fallback.
- Log exposure before claiming anything online: without impressions,
  offline P@k cannot separate preference from availability.
- Any live test must handle seasonality (the Oct-Nov window flatters
  popularity) and stock awareness, neither of which this offline
  study can measure.
