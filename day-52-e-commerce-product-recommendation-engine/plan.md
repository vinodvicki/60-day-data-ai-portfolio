# Day 52 — Build plan (Stage 2: Planner)

Source of truth: `research_brief.md`. No extra web searches. If brief and
plan disagree, plan wins and the difference is noted. Differences from the
brief, decided here:

1. **Cohort = disjoint Option B, not full 502** (§2) — brief recommended
   full deduplicated 502; plan restricts to `Year 2009-2010` before
   2010-12-01 so no transaction overlaps Days 10–12.
2. **Validation relevant window is bounded** `[2010-08-01, 2010-10-01)`.
   The brief's unbounded "first basket on/after cutoff" would let a
   validation customer's first return fall inside the test window, so
   tuning would indirectly touch test-period baskets. Bounded window
   fixes that; eligible counts are therefore re-measured by the coder,
   not copied from the brief.
3. **Offline extract also carries item descriptions** (quarterly
   description-count files, §2.3). The brief's interaction extract alone
   cannot rebuild the item catalogue or TF-IDF cold-start path offline.
4. **No full-period demo refit.** The Streamlit demo serves the exact
   test-train-fitted (`< 2010-10-01`) models that produced the holdout
   metrics, labelled as such. One fitted artefact set, no conflation.

## 1. Problem, audience, questions

Roadmap: "E-commerce Product Recommendation Engine — Recommend related
items with a simple collaborative or content-based method and offline
validation. GitHub deliverable: Recommendation demo and precision@k
results." Suggested data for the cluster: UCI Online Retail.

What this project can honestly deliver: a next-basket recommender for
identified wholesale customers of one UK gift-ware retailer
(2009-12-01–2010-11-30 cohort, §2), comparing a popularity baseline,
item–item collaborative filtering (which also powers the "related
items" demo) and own-code implicit-feedback ALS, validated on a
temporal holdout with precision@k first. It cannot deliver online
uplift, revenue impact, or consumer-storefront performance (see
caveats, §2.4 and §9 — prominent in every output, not footnotes).

Audience: an e-commerce / merchandising analyst or ML engineer deciding
whether personalised next-basket recommendations beat a best-seller
list for repeat wholesale buyers, and what a related-items widget would
surface.

Questions:
- Q1 (baseline strength): How concentrated is demand (basket sizes,
  popularity concentration), and how strong is a pure popularity
  ranking on next-basket precision@k?
- Q2 (personalisation): Do item–item CF and implicit ALS beat
  popularity on temporal-holdout P@5/P@10 (primary P@10), Recall@K and
  NDCG@K — overall, on the new-item-only slice, and by customer
  history length?
- Q3 (related items): What do CF neighbours vs description TF-IDF
  neighbours look like for popular items — do they agree, and which is
  usable for a new item with no purchase history?
- Q4 (cold start & coverage): What share of the test window is cold
  (new customers, unseen items), what does the popularity/TF-IDF
  fallback serve them, and does personalisation widen catalog coverage
  or collapse onto best-sellers?

## 2. Data

### 2.1 Cohort decision (the overlap call)

Online Retail II, UCI 502, Chen (2012), CC BY 4.0,
DOI 10.24432/C5CG6D. Public zip, no key:
`https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip`
(lowercase only; capitalised variant 404s). Verified by researcher
2026-12-29: HTTP 200 on retry after one transient 502, zip
45,622,418 B, SHA-256
`572e36277c2390fbfde10664750731e0a86f55e33470d91919085f0408e67bfb`,
single member `online_retail_II.xlsx` 45,622,278 B, SHA-256
`bcbe73b35f5b7babf197fb0cb983a11f5d9ff929078d4aa53d171b1f2df2e980`.
Coder re-downloads with retry-with-backoff, re-verifies both hashes,
records them in `data/data_source.json`; mismatch = stop and report,
never proceed silently, never fall back to synthetic on hash mismatch.

**Decision: disjoint cohort.** Use only sheet `Year 2009-2010` with
`InvoiceDate < 2010-12-01`. Rationale, in order:

- Portfolio rule is no duplicates / no copying, perfection over speed.
  Full 502's second sheet is essentially the same 2010–2011
  transactions Days 10–12 already used (UCI 352). A different task on
  ~50% identical transactions is defensible with disclosure, but the
  disjoint year needs no disclosure gymnastics and is the stronger
  portfolio claim: *new year, new task, zero transaction overlap*.
- The disjoint cohort is still large: expected filtered 391,850 lines,
  4,239 customers, 3,998 items, 18,192 invoices (researcher counts;
  coder asserts, mismatch = investigate). Test cutoff 2010-10-01 gives
  an expected 1,832 eligible customers — ample for P@k with bootstrap
  CIs.
- Runtime and committed-data size roughly halve (§2.3), keeping the
  pipeline/tests budget in §5 comfortable.
- Cost, stated openly: ~8 months of train history instead of ~22, so
  sparser customer histories and likely lower absolute P@k than a
  full-502 build. That is the honest price of distinctness; README
  states the restriction and why in the first data paragraph, and
  names the full-502 alternative as future work, not as a result.

The `Year 2010-2011` sheet is never read into the cohort (the workbook
is downloaded whole because UCI ships one file; sheet 2 rows are
excluded before any counting, and `data_quality.csv` records the
exclusion). Sheet-overlap deduplication across sheets is therefore
moot; within-sheet exact duplicates are still removed (§2.2). A test
asserts `max(InvoiceDate) < 2010-12-01` on the committed extract.

Licence gap carried from the brief: the fetched UCI 502 page truncated
before its licence section; CC BY 4.0 is corroborated by independent
citations of the DOI. Publisher visually confirms the licence footer
on the live UCI page before push and records that check in
`publisher_handoff.md`. Attribution everywhere: Chen, D. (2012).
Online Retail II [Dataset]. UCI Machine Learning Repository.
https://doi.org/10.24432/C5CG6D — CC BY 4.0.

### 2.2 Cleaning and interaction definition (locked order)

Read sheet `Year 2009-2010` only, with `Invoice`/`StockCode` as
strings, `Customer ID` as nullable integer rendered without decimals.
Actual file headers: `Invoice`, `StockCode`, `Description`,
`Quantity`, `InvoiceDate`, `Price`, `Customer ID`, `Country` (code uses
the file's names, not the UCI page's). Then, in order, recording the
line count after every step for `data_quality.csv`:

1. `InvoiceDate < 2010-12-01` (disjointness cut; drops the
   01–09 Dec 2010 overlap block).
2. Drop exact-duplicate rows.
3. Drop cancellation invoices (`Invoice` starts with `C`).
   Cancellations are excluded, never negative feedback (no link field
   to the original purchase; a cancelled wholesale order is not
   dislike). Stated in every doc.
4. Drop `Quantity <= 0`.
5. Drop `Price <= 0` (data errors / free items, not purchases).
6. Drop missing `Customer ID` (anonymous lines cannot be personalised
   or evaluated; results describe identified customers only).
7. Drop non-product stock codes: `StockCode` not starting with a digit
   (`POST`, `DOT`, `M`, `BANK CHARGES`, gift vouchers, …).
   Letter-suffixed product codes (`85123A`) are kept.

Expected result: 391,850 lines / 4,239 customers / 3,998 items /
18,192 invoices. **Interaction** = one identified customer bought one
product in one invoice; the analysis grain is distinct
`(customer_id, invoice, stock_code)` basket lines (count measured by
coder, ≤ 391,850). Quantity and price are not preference strength
(wholesale bulk; brief §"Interaction definition") and are not carried
into the extract. Repeat-purchase count per customer–item = number of
distinct invoices containing the item, used only as ALS confidence
(§4.3).

### 2.3 Raw-commit strategy and size budget

The 45.6 MB workbook breaches the portfolio rule (<1 MB/file,
<5 MB/day) and **must not be committed**. `.gitignore` adds
`data/raw/*.zip` and `data/raw/*.xlsx` on top of the Day 51 list;
`data/` itself is never excluded. Fetch is stdlib
`urllib`/`zipfile` + SHA-256 verification against `data_source.json`.

Committed offline cache = derived extract, labelled honestly as such
in `data/README.md` (not the raw workbook), deterministic gzip
(mtime=0, sorted rows, Day 50 pattern), partitioned by calendar
quarter so every file is <1 MB:

- `data/raw/interactions_2009Q4.csv.gz` … `interactions_2010Q4.csv.gz`
  (5 files; 2010Q4 = Oct–Nov only). Columns:
  `customer_id,invoice,invoice_date,stock_code`, distinct basket
  lines, sorted by `(invoice_date, invoice, stock_code)`.
  Estimated ~1.4 MB total (half the brief's measured 2.81 MB for the
  full cohort; coder measures and records exact bytes — estimate is
  not a published number).
- `data/raw/item_description_counts_2009Q4.csv.gz` …
  `…_2010Q4.csv.gz` (5 files). Columns:
  `stock_code,description,line_count` over cleaned lines in that
  quarter, sorted. This is what makes catalogue/TF-IDF rebuildable
  offline and lets modal description be computed inside any train
  window (leakage guard, §4.5). Estimated <0.3 MB total; coder
  measures.
- `data/data_source.json` — URL, DOI, licence, attribution, download
  date, both SHA-256 hashes, sheet row counts, cleaning-funnel counts
  (provenance constants the offline rebuild copies into
  `data_quality.csv`, since the funnel cannot be re-derived from the
  post-cleaning extract), extract file inventory with byte sizes and
  row counts, `synthetic: false`, cohort restriction note.

Budget: raw extracts ≤2.0 MB, processed ≤1.0 MB (§6), total `data/`
≤3.0 MB — inside the 5 MB/day cap with headroom. Live fetch must
regenerate both extract families byte-identically; `--offline` /
`--use-cache` rebuilds every processed table from the committed
extracts with no network, byte-identical (§5). Synthetic fallback only
if UCI is unreachable after retries, labelled `synthetic: true`,
seed 42, never overwriting the real extract; hash mismatch is never a
synthetic trigger.

### 2.4 Honesty caveats (README, insights, methods, dashboard, notebook)

- **Wholesale, not consumer retail.** One UK non-store gift-ware
  retailer; many customers are wholesalers; baskets are large
  (full-cohort median 15 distinct items; disjoint-cohort figure
  measured by coder). Next-basket reorder prediction, not storefront
  browsing recommendation.
- **Purchase ≠ preference.** No ratings, clicks, views, exposure,
  stock-outs or returns reasons. Unpurchased ≠ disliked; items never
  shown could never be bought. Reorders (a large share of relevant
  baskets) are restocking, not discovery — hence the separate
  new-item slice (§4.1).
- **Offline P@k ≠ online uplift.** No A/B test, no position bias, no
  revenue claim. Oct–Nov test window is pre-Christmas gift-ware
  seasonality; popularity is seasonally inflated and that confound is
  named wherever test numbers appear.
- **Identified customers only** (anonymous lines dropped, §2.2);
  2009–2010 data from one retailer — not current, not generalisable
  to modern e-commerce. Not a production recommender.
- **Cohort restriction disclosed**: 2009-12-01–2010-11-30 slice of
  UCI 502 chosen for zero overlap with Days 10–12 (§2.1).

## 3. File tree (exact, mirroring Day 51)

```
day-52-e-commerce-product-recommendation-engine/
├── README.md requirements.txt pyproject.toml LICENSE
├── .gitignore .pre-commit-config.yaml
├── research_brief.md plan.md test_report.md publisher_handoff.md
├── checkpoint-stage1-researcher.md … checkpoint-stage5-optimizer.md
├── data/README.md data/data_source.json
│   ├── raw/interactions_2009Q4..2010Q4.csv.gz            (5 files, §2.3)
│   ├── raw/item_description_counts_2009Q4..2010Q4.csv.gz (5 files, §2.3)
│   └── processed/*.csv (13 tables, §6)
├── docs/methods_and_caveats.md
├── notebooks/analysis.ipynb
├── outputs/insights_summary.md outputs/charts/01..05_*.png
├── screenshots/dashboard.png
├── src/__init__.py features.py metrics.py model.py
│       data_pipeline.py make_charts.py app.py requirements.txt
└── tests/conftest.py test_features.py test_metrics.py test_model.py
          test_pipeline.py test_offline.py test_make_charts.py
          test_smoke.py
```

Per-file responsibilities:
- `README.md` — problem, cohort restriction + overlap rationale,
  headline findings (verified numbers only), model-comparison chart,
  how to run (fetch vs offline), caveats up front, attribution + DOI.
- `LICENSE` — as Day 51 (MIT, code); data licence CC BY 4.0 credited
  in README and `data/README.md` (code licence ≠ data licence, say so).
- `requirements.txt` / `src/requirements.txt` — identical pins (§7).
- `pyproject.toml` — Day 51 config verbatim in substance (ruff/black
  line-length 88, pytest testpaths, coverage source `src`, mypy
  strict: `disallow_untyped_defs`, run from inside the day folder).
- `.gitignore` — Day 51 list plus `data/raw/*.zip`, `data/raw/*.xlsx`;
  must **not** exclude `data/` or the committed `*.csv.gz` extracts.
- `.pre-commit-config.yaml` — copy of Day 51 / scaffold version.
- `research_brief.md`, `plan.md` — stages 1–2, unedited by later roles.
- `checkpoint-stage{1..5}-*.md` — one handoff per role (produced /
  verified numbers / gaps / next step), per AGENTS.md.
- `test_report.md` — tester only: commands, exit codes, one coverage
  figure, smoke gate record, hand-validated metric (§7), chart
  legibility, pipeline/test runtimes.
- `publisher_handoff.md` — publisher only: frozen-tree check, UCI
  licence-footer visual confirmation (§2.1), push, live-link check.
- `data/README.md` — source, DOI, licence, cohort restriction and
  why, schema, cleaning funnel, extract-as-derived-cache honesty,
  file inventory with sizes, rebuild commands (fetch / offline).
- `data/data_source.json` — §2.3 contents.
- `data/raw/*.csv.gz` — exactly the 10 extract files in §2.3.
- `data/processed/*.csv` — exactly the 13 tables in §6, nothing else.
- `docs/methods_and_caveats.md` — full method: cohort, cleaning,
  temporal protocol, models with formulas, tuning rule, leakage
  audit, cold start, limitations, what a real deployment would need
  (exposure logging, online A/B, freshness, stock awareness).
- `notebooks/analysis.ipynb` — executed end-to-end, 0 errors; resolves
  project root from notebook location (`_find_root()`), never cwd
  alone; reads processed CSVs + extracts, reproduces headline
  numbers, caveats in prose.
- `outputs/insights_summary.md` — Q1–Q4 answered with numbers tied to
  CSVs; recommendations framed as hypotheses, no uplift claims.
- `outputs/charts/01..05_*.png` — exactly the 5 charts in §6.
- `screenshots/dashboard.png` — real capture of the running Streamlit
  app (tester gate), never a mock/composite unless flagged as such.
- `src/__init__.py` — package marker (docstring only).
- `src/features.py` — cohort constants (cutoffs, cleaning rules),
  interaction/basket construction from extract or workbook frame,
  customer–item sparse matrix builder with stable ID ordering
  (sorted customer IDs, sorted stock codes), modal-description and
  TF-IDF content features (train-window only), leakage-guard helpers
  (assert train max date < cutoff; assert extract max date <
  2010-12-01).
- `src/metrics.py` — Precision@K, Recall@K, NDCG@K (binary relevance),
  HitRate@K, catalog/user coverage, per-customer metric frame,
  customer-level bootstrap CI for paired differences vs popularity,
  segment aggregation. Pure functions on ranked lists / relevant sets.
- `src/model.py` — popularity ranker, item–item CF (cosine +
  shrinkage, sparse top-neighbour store), own-code implicit ALS,
  TF-IDF related-items, validation tuning driver, locked-config refit,
  next-basket scoring with deterministic tie-breaks.
- `src/data_pipeline.py` — fetch/verify workbook, clean, write
  extracts + all 13 processed CSVs; `--offline`/`--use-cache` rebuild
  from committed extracts, byte-identical processed output.
- `src/make_charts.py` — the 5 PNGs from processed CSVs only.
- `src/app.py` — Streamlit dashboard (§6); reads committed CSVs only;
  demo serves test-train-fitted models via committed recommendation
  tables, labelled with the 2010-10-01 fit cutoff.
- `tests/conftest.py` — shared fixtures (tiny synthetic interaction
  frame with known baskets/relevant sets; never the real data for
  unit logic).
- `tests/test_features.py` — cleaning rules on fixture rows
  (cancellation, quantity/price, missing customer, non-product code,
  Dec-2010 cut), basket dedupe, matrix ID ordering, modal-description
  tie-break, **leakage guards**: post-cutoff-only item/customer never
  enters a fitted artefact; extract max-date assertion.
- `tests/test_metrics.py` — hand-computed P@K/R@K/NDCG@K/HitRate and
  coverage on known ranked lists (incl. empty-relevant and
  shorter-than-K cases); bootstrap determinism (seed 42) and paired
  difference sign.
- `tests/test_model.py` — popularity ordering + tie-break; item–item
  cosine/shrinkage on a known toy matrix, top-N truncation, related
  items exclude self; ALS on toy data recovers planted structure
  (known user–item affinity ranks top), determinism (same seed →
  identical factors/scores), non-finite guard; TF-IDF neighbours on
  toy descriptions; tuning driver selects by validation P@10 only.
- `tests/test_pipeline.py` — extract write/read round-trip on fixture,
  deterministic-gzip bytes stable across two writes, processed
  outputs written with expected columns, funnel counts recorded.
- `tests/test_offline.py` — offline rebuild from committed extracts
  produces byte-identical processed CSVs (hash compare). Byte-compared
  tables must contain **no environment `*_version` rows, no runtimes,
  no generated-at timestamps** (Day 51 lesson) — enforced by schema,
  not by normalisation hacks.
- `tests/test_make_charts.py` — 5 chart files created, non-trivial
  size, model-comparison values match `model_metrics.csv`.
- `tests/test_smoke.py` — app imports / data-loading functions run
  headless (full server smoke is the tester gate, §7).

## 4. Analysis design

### 4.1 Temporal next-basket protocol (locked)

Random user–item splits are banned (future leakage). Two global
temporal cutoffs, relevant set = distinct items in the customer's
**first basket inside the evaluation window**, eligible = ≥1 train
basket before the cutoff **and** a first basket inside the window:

- **Validation**: train `InvoiceDate < 2010-08-01`; window
  `[2010-08-01, 2010-10-01)`. All tuning here, never on test.
- **Test**: train `InvoiceDate < 2010-10-01`; window
  `[2010-10-01, 2010-12-01)` (cohort end). Expected 1,832 eligible
  (researcher count under the same test definition; coder asserts).
  Test touched once, after locking (§4.4).

Candidate pool = items present in the respective train window.
**Primary slice**: repeats included — already-bought items stay
candidates, because wholesale reordering is the business reality and
excluding owned items makes repeat relevant items unreachable.
**Secondary slice**: new-item-only (relevant = items not in train
history; owned items excluded from candidates; customers with zero
new relevant items excluded from that slice and counted). The two
definitions are never mixed in one number; every table/chart labels
its slice.

Metrics per customer, macro-averaged, K ∈ {5, 10}: **Precision@K
(primary; roadmap deliverable)**, Recall@K (with the arithmetic
ceiling explained wherever shown: mean relevant basket ≈ 20+ items,
so Recall@10 is capped well below 1), NDCG@K (binary relevance),
HitRate@K as context. Plus catalog coverage@K (share of train items
recommended to ≥1 eligible customer) and user coverage. Headline
test differences vs popularity get customer-level bootstrap 95% CIs
(1,000 resamples, seed 42, paired per-customer P@10 and NDCG@10
differences). Segment results by train-history length (1 basket /
2–3 / 4+) at K=10 — aggregate-only reporting hides cold-start
failure. If a personalised model does not beat popularity, the docs
say so plainly; popularity is a serious competitor, not a straw man.

### 4.2 Popularity baseline (always reported first)

Rank by distinct train customers per item, descending; deterministic
tie-break by stock code ascending. No variants, no tuning — one fixed
baseline so every comparison is interpretable. Same ranking served to
every customer (and to cold customers, §4.6).

### 4.3 Personalised models (own code, numpy/scipy/sklearn only)

No `implicit`/`lightfm`/`surprise` or any recsys library; no copied
code. All fitted artefacts from the train window only (§4.5).

**Item–item CF.** Binary customer–item matrix `X` (train). Cosine
similarity between item columns, with co-occurrence shrinkage
`sim' = sim · cooc / (cooc + β)`, `cooc` = customers who bought both.
Keep top-50 neighbours per item (self excluded), stored sparse
(float32); never a dense item×item matrix in committed artefacts, and
similarity is computed in item blocks of 256 so peak memory stays
bounded. Customer score = sum of `sim'` over the customer's train
items to each candidate, using only the top-`n_neighbours` stored
neighbours per profile item. Tune on validation (§4.4):
β ∈ {0, 25, 100} × n_neighbours ∈ {10, 20, 50} (9 configs; similarity
recomputed per β, neighbour truncation is a scoring-time slice).
This model also powers related-items (item → its top neighbours).

**Implicit ALS (Hu–Koren–Volinsky, from scratch).** Preference
`p = 1` for observed customer–item pairs; confidence
`c = 1 + α · min(invoice_count, 5)`. Alternating ridge solves with
the standard `YᵀY + Yᵀ(C−I)Y` Gram trick over observed items only,
float64, factors initialised `N(0, 0.01)` with `numpy` Generator
seed 42 (item factors first; user factors solved, not initialised
randomly). Fixed 10 iterations, no early stopping on any evaluation
window. Four pre-registered configs (not a full factorial, to bound
runtime): (f=16, α=5, λ=0.1), (f=32, α=5, λ=0.1), (f=32, α=20,
λ=0.1), (f=32, α=5, λ=1.0). Score = user·item dot product; ties
broken by stock code. Non-finite factors or validation P@10 = 0
triggers the documented fallback: TruncatedSVD (f=32, seed 42) on the
TF-IDF-weighted (row-normalised) interaction matrix, labelled
`svd_fallback` in every table — never silently renamed ALS. Runtime
fallback ladder in §5 applies before the SVD fallback.

**Content TF-IDF (cold-start / ablation, not a headline model).**
Modal description per stock code computed from the train window only
(ties → lexicographically smallest). `TfidfVectorizer` word n-grams
1–2, `min_df=2`, `max_features=5000`, `sublinear_tf=True`, fitted on
train descriptions only. Related items = cosine top-10. Used for
new-item fallback and the Q3 comparison; not scored in the headline
next-basket table (a description-only ranker has no customer signal —
scoring it as a peer would mislead). Its neighbour overlap with CF
(Jaccard@10 on the top-50 popular items) is reported descriptively.

### 4.4 Tuning and locking rule (validation only)

Selection metric: **validation P@10, primary slice**. Per family,
pick the config with highest validation P@10; tie-break by validation
NDCG@10, then by the simpler/smaller config (larger β, fewer
neighbours, fewer factors, in that order). Popularity is not tuned.
Locked configs are refit once on the full test-train window
(`< 2010-10-01`) and evaluated on test exactly once. No config,
threshold or slice definition changes after seeing test numbers; any
post-test change voids the test claim and must be reported as a new
validation result. `validation_tuning.csv` records every config tried
(all 9 item–item + 4 ALS), so the search space is auditable;
`model_meta.csv` records the locked configs and that selection used
validation only.

### 4.5 Leakage guards

Similarity matrices, popularity counts, ALS factors, item catalogue,
modal descriptions and TF-IDF vocabulary are computed from the train
window only, for both cutoffs. No evaluation-window basket, customer
or item influences any score. Enforced by construction (single
train-frame entry point in `features.py`) and by tests: max train
date < cutoff asserted for every fitted artefact; a synthetic
post-cutoff-only item never appears in any recommendation; a
post-cutoff-only description token never enters the TF-IDF vocabulary.
Cohort disjointness guard: extract max date < 2010-12-01 (§2.1).
Demo recommendations come from the test-train-fitted models only —
no full-period refit anywhere (§"Differences", item 4).

### 4.6 Cold start (explicit, counted, served)

At the test cutoff: customers whose first-ever basket is in the test
window have no train history — excluded from eligible metrics,
counted in `split_summary.csv` / `cold_start_summary.csv`, served the
train-popularity top-10 in the demo. Relevant items never seen in
train are unreachable by every model — their share of relevant items
is reported as a recall ceiling, not hidden. New-item path: TF-IDF
neighbours from its description (§4.3); items with missing/empty
descriptions fall back to popularity and are counted. Segment table
(§4.1) shows the 1-basket-history customers separately so near-cold
performance is visible.

## 5. Determinism, runtime and reproducibility

Seed 42 everywhere (ALS init, bootstrap, demo sample); `n_jobs=1`
where applicable; stable ID ordering (sorted customer IDs / stock
codes); deterministic tie-breaks by stock code in every ranking;
processed floats 6 dp. **Runtime budget: full pipeline (offline mode)
+ pytest < 8 minutes** on the build machine; coder records both
runtimes in the checkpoint, tester in `test_report.md` (runtimes
never enter byte-compared tables, §3). Sparse limits that keep this
true: item–item top-50 neighbours, 256-item similarity blocks,
float32 similarity store; ALS ≤32 factors, 10 iterations, 4 validation
configs + 1 refit; scoring only eligible customers (~1.8k test) via
sparse profile × neighbour matrix / dense factor dot products.
Pre-registered runtime fallback ladder if one ALS fit exceeds 90 s:
(1) drop the f=32, α=20 config; (2) drop to the two f=16/f=32 α=5
configs; (3) iterations 10 → 8. Any ladder step taken is recorded in
`model_meta.csv` and the coder checkpoint — decided on timing only,
before seeing validation scores for the dropped configs.
`python src/data_pipeline.py --offline` rebuilds all processed CSVs
(and, via `make_charts.py`, charts) from committed extracts with no
network; rebuild must be **byte-identical** (hash-verified in
`test_offline.py` and by the tester). Live fetch regenerates the
extracts byte-identically from the SHA-verified workbook.

## 6. Processed tables (12, exact), charts (5), dashboard

Processed CSVs in `data/processed/` — these 13, no more, no fewer.
No `*_version` rows, no runtimes, no timestamps in any of them (§3).
Size budget ≤1.0 MB total; per-customer and demo tables are the only
large ones and are bounded as specified.

1. `data_quality.csv` — cleaning funnel (lines after each §2.2 step),
   cohort counts (lines/customers/items/invoices/basket lines),
   missing-value counts, Dec-2010 exclusion count, disjointness
   assertion result. Funnel rows are provenance constants from
   `data_source.json` in offline mode (§2.3).
2. `basket_summary.csv` — basket-size quantiles (distinct items per
   invoice), baskets-per-customer and items-per-customer quantiles,
   popularity concentration (top-10/top-100 share of customer–item
   pairs, top item's customer share) on the test-train window.
3. `split_summary.csv` — per cutoff (validation/test): train
   lines/customers/items/invoices, eligible customers, cold
   customers, mean/median relevant basket size, repeat share of
   relevant items, unseen-item share, new-item-slice eligible count.
4. `item_catalogue.csv` — test-train items: stock code, modal
   description (train window), distinct train customers, train
   basket lines, popularity rank. (~3.7k rows expected.)
5. `validation_tuning.csv` — every config tried (§4.4): family,
   hyperparameters, validation P@5/P@10/R@10/NDCG@10/coverage@10,
   selected flag. Popularity row included as reference.
6. `model_metrics.csv` — long form: split (validation/test) × model
   (popularity/item_item/als) × slice (primary/new_item) × K (5/10):
   P@K, R@K, NDCG@K, HitRate@K, catalog coverage@K, eligible n.
   Validation rows use locked configs refit on validation-train;
   test rows are the single locked evaluation.
7. `segment_metrics.csv` — test, primary slice, K=10, by
   history segment (1 / 2–3 / 4+ train baskets) × model: n, P@10,
   R@10, NDCG@10.
8. `per_customer_test_metrics.csv` — eligible test customers × model:
   customer_id, relevant count, hits@5, hits@10, P@5, P@10, R@10,
   NDCG@10, history segment. (~1,832 × 3 rows; source for bootstrap
   and hand validation.)
9. `bootstrap_ci.csv` — test paired differences vs popularity
   (item_item, als × P@10, NDCG@10): mean difference, 95% CI,
   resamples (1,000), seed (42).
10. `cold_start_summary.csv` — cold customers in test window (count,
    share), unseen relevant items (count, share), items without
    usable description, popularity fallback top-10 list, TF-IDF
    catalogue coverage.
11. `demo_recommendations.csv` — deterministic seed-42 sample of 100
    eligible test customers × 3 models × top-10 (rank, stock code,
    description, score), plus the cold-start popularity top-10.
    Bounded at ~3,010 rows; full lists for all customers are
    regenerated by the pipeline, not committed.
12. `related_items.csv` — top-50 popular test-train items × method
    (item_item_cf / tfidf_content) × top-10 neighbours (rank, stock
    code, description, similarity), plus per-item Jaccard@10 between
    methods as a summary row set. Bounded at ~1,000 rows.
13. `model_meta.csv` — locked hyperparameters per family, cutoffs,
    seed, candidate-pool rule, selection source = validation,
    runtime-ladder step if any. No versions/runtimes/timestamps.

Coder must not add a 14th table without a plan change.

Charts in `outputs/charts/` — exactly 5 PNGs, legible at README width,
axes to scale (bars from zero), counts labelled, caveat in subtitle
where a chart could be misread:
1. `01_basket_and_popularity_concentration.png` — two panels: basket
   size distribution (distinct items per invoice, median marked) and
   cumulative share of customer–item pairs by item popularity rank
   (top-10/top-100 annotated); subtitle "wholesale baskets — reorder
   prediction, not storefront browsing".
2. `02_model_comparison_precision_at_k.png` — grouped bars: test
   P@5/P@10 by model, primary vs new-item slice side by side,
   popularity first; bootstrap CI whiskers on P@10 differences noted
   in caption; subtitle "temporal holdout Oct–Nov 2010 —
   pre-Christmas seasonality, offline only".
3. `03_performance_by_history_segment.png` — P@10 by history segment
   (1 / 2–3 / 4+ baskets) × model with segment n labelled; shows
   where personalisation helps or fails near cold start.
4. `04_coverage_vs_precision.png` — scatter: catalog coverage@10 (x)
   vs P@10 (y), one point per model × slice, labelled; popularity
   collapse (low coverage) vs personalised spread made visible.
5. `05_relevant_basket_composition_and_cold_start.png` — stacked
   composition of relevant test items (repeat / new-but-seen-in-train
   / unseen-in-train) with cold-customer share annotated; subtitle
   "unseen items cap achievable recall for every model".

Dashboard (`src/app.py`, Streamlit, reads committed CSVs only):
- Header KPI row: cohort window, customers/items, eligible test
  customers, best test P@10 vs popularity P@10 (with CI), catalog
  coverage — each with its caveat caption; fit-cutoff label
  "models fitted on data before 2010-10-01" in the header.
- Tab 1 "Recommendations demo": pick a sampled customer (from
  `demo_recommendations.csv`) → top-10 per model side by side with
  descriptions; cold-start view shows popularity fallback, labelled.
- Tab 2 "Related items": pick a top-50 item → CF neighbours vs TF-IDF
  neighbours side by side with similarities and Jaccard@10.
- Tab 3 "Offline validation": model comparison + segment + coverage
  tables/charts, tuning table (validation), bootstrap CIs, protocol
  diagram in text (cutoffs, windows, slices).
- Tab 4 "Data & cold start": funnel, basket/popularity summary,
  split summary, cold-start counts and fallback list.
- Tab 5 "Methods & caveats": provenance, DOI/licence, cohort
  restriction, wholesale/seasonality/offline-only limitations, what a
  real deployment would need.
No live scoring of new customers/items is claimed anywhere in the app;
the demo serves committed tables from the cutoff-fitted models.

## 7. Dependencies and quality gates

Day 51 pins verbatim (Python 3.12.3) plus one justified addition,
`openpyxl==3.1.5` (pandas xlsx reader; absent from Day 51's venv;
exactly the version Days 10–12 verified for this workbook format).
Coder installs and verifies it in the Day 52 venv before handoff.
`requests` unused (stdlib fetch) but kept for pin consistency.

```
pandas==3.1.1
numpy==2.5.5
matplotlib==3.11.2
plotly==7.1.0
streamlit==1.67.0
requests==2.34.2
pytest==9.2.0
pytest-cov==7.1.0
jupyter==1.1.1
nbformat==5.11.1
scikit-learn==1.9.1
scipy==1.18.1
openpyxl==3.1.5
```

Gates (coder before handoff; tester re-runs; CI enforces):
- venv exists with pinned deps installed; coder hands off a working
  venv. Pipeline (offline) + pytest runtime < 8 min (§5), recorded.
- `black --check` + `ruff check` clean; `mypy src tests` clean, run
  from inside the day folder (strict-by-default, typed tests included).
- `pytest` passes with coverage at/above the CI threshold
  (`--cov=src --cov-fail-under=30` per current CI); **one** coverage
  figure recorded in `test_report.md` (app.py exercised by smoke, not
  pytest — expected, stated openly).
- Notebook executed, 0 errors; offline rebuild byte-identical (§5);
  no version/runtime/timestamp rows in byte-compared tables.
- Streamlit smoke (tester, mandatory): fresh port ≥8502 (never 8501),
  HTTP 200 on `/` and `/_stcore/health`, clean log, real full-page
  screenshot to `screenshots/dashboard.png`, server killed, port
  verified free; port/statuses/screenshot size recorded.
- **Hand-validation target (exact)**: tester independently recomputes,
  from the committed extracts + `item_catalogue.csv` only (no src/
  imports), the popularity P@10 and NDCG@10 for the eligible test
  customer with the smallest customer_id: relevant set = distinct
  items in that customer's first basket in `[2010-10-01, 2010-12-01)`
  from the interaction extracts; ranked list = popularity ranks 1–10
  from `item_catalogue.csv`; hits, P@10 = hits/10 and binary-relevance
  NDCG@10 must match that customer's popularity row in
  `per_customer_test_metrics.csv` exactly (6 dp). All 5 charts
  legibility-checked; every published number verified against
  committed CSVs.
- Orchestrator validate 11/11; data <1 MB/file, <5 MB/day (budget
  §2.3); `.gitignore` diffed against §3 (data/ and `*.csv.gz` not
  excluded; workbook/zip excluded); no secrets; workbook not staged.
- Publisher frozen-tree check immediately before push: every file the
  READMEs reference exists on disk; UCI licence footer visually
  confirmed (§2.1); live GitHub page renders.
- Root updates (publisher/optimizer, spec): root `README.md` day-52
  table row mirroring the Day 51 row format — dataset + DOI + licence,
  cohort restriction (2009–2010 disjoint slice, zero overlap with
  Days 10–12), eligible test n, headline test P@10 per model vs
  popularity with CI, new-item slice result, coverage, wholesale/
  offline caveats, pytest count + single coverage figure, status
  Done with date — plus the Day 52 headline-findings paragraph and
  insights link in the Day 51 positions. Root `CHANGELOG.md`: new
  dated `## YYYY-MM-DD — Day 52: E-commerce Product Recommendation
  Engine` entry at the top of the dated entries, mirroring Day 51's
  entry structure (source/hashes/extract sizes, cohort decision,
  protocol, locked hyperparameters, headline metrics, caveats, test
  counts). No other root files change; Dependabot config already
  covers every day's `requirements.txt` (verify day-52 entry exists
  or is glob-covered, add if the config enumerates days explicitly).

## 8. Success checklist (gate)

- [ ] Cohort disjoint: only `Year 2009-2010`, `InvoiceDate <
      2010-12-01`; extract max-date test passes; restriction +
      rationale prominent in README/data README/methods/app
- [ ] Workbook SHA-256 verified (zip + xlsx), never committed;
      extracts deterministic-gzip, ≤1 MB/file, `data/` ≤5 MB total;
      live fetch regenerates extracts byte-identically
- [ ] Cleaning funnel recorded; expected cohort counts
      (391,850 / 4,239 / 3,998 / 18,192) asserted or
      stop-and-report; cancellations excluded-not-negative stated
- [ ] Temporal protocol honoured: validation window bounded
      `[2010-08-01, 2010-10-01)`, test `[2010-10-01, 2010-12-01)`;
      no random split anywhere; test touched once after locking
- [ ] Tuning on validation P@10 only; all 13 configs in
      `validation_tuning.csv`; locked configs refit on test-train;
      `model_meta.csv` records selection source
- [ ] Popularity reported first; item–item CF + own-code ALS compared
      on P@5/P@10 (primary P@10), R@K, NDCG@K, HitRate, coverage;
      primary (repeats) and new-item slices never mixed
- [ ] Bootstrap 95% CIs for test P@10/NDCG@10 differences vs
      popularity; segment table by history length; honest verdict if
      personalisation does not beat popularity
- [ ] Leakage guards pass (train-only artefacts, post-cutoff item/
      token tests, TF-IDF vocab train-only); demo = cutoff-fitted
      models, labelled, no full-period refit
- [ ] Cold start counted and served (popularity for new customers,
      TF-IDF for new items, unseen-item recall ceiling reported)
- [ ] Exactly 13 processed CSVs and 5 charts as specified; charts
      legible, to scale, caveats on-chart where misreadable
- [ ] black/ruff/mypy clean; pytest + coverage recorded (one figure);
      pipeline + pytest < 8 min, runtimes recorded in reports only
- [ ] Notebook executed, 0 errors; offline rebuild byte-identical;
      no version/runtime/timestamp rows in byte-compared tables
- [ ] Streamlit smoke ≥8502, HTTP 200 + health, real screenshot,
      server killed, port free
- [ ] Hand-validated popularity P@10/NDCG@10 exact (§7);
      orchestrator validate 11/11; data-size and .gitignore rules
      honoured; workbook/zip absent from staged files
- [ ] README/insights/methods/dashboard carry wholesale,
      purchase≠preference, seasonality, offline-only and
      cohort-restriction caveats prominently; attribution Chen
      (2012), DOI 10.24432/C5CG6D, CC BY 4.0; every number verified
      against committed CSVs
- [ ] Root README row + findings paragraph and CHANGELOG entry per
      §7 spec; UCI licence footer visually confirmed (publisher)
- [ ] Frozen-tree check; staged files md5-identical to disk (publisher)

## 9. Risks

Overlap is the headline portfolio risk: full 502 would re-use Days
10–12 transactions — mitigated by the disjoint cohort (§2.1), at the
cost of sparser histories; if validation P@10 for every model is near
zero, that is a finding to report (with the popularity comparison),
not a reason to silently switch cohorts mid-build. Wholesale reorder
behaviour inflates primary-slice scores via repeats — the new-item
slice and repeat-share reporting keep discovery performance honest.
Pre-Christmas seasonality inflates popularity in the Oct–Nov test
window; a personalised win there is meaningful, a loss must be
reported with the confound named, not explained away. ALS is the main
implementation risk (own code, confidence weighting, scale) — toy
tests, determinism checks, non-finite guard, runtime ladder and the
labelled SVD fallback bound it; item–item CF is the dependable
personalised model and the related-items deliverable does not depend
on ALS succeeding. Large baskets make Recall@K look small by
arithmetic — P@K primary, ceiling explained. Description quality
(missing/variant text) limits TF-IDF; modal-description and coverage
counts make the limit visible. One retailer, 2009–2010, identified
customers only: no generalisation claim beyond this cohort.
