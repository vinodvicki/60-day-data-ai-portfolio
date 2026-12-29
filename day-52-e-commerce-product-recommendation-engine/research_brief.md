# Day 52 — Research brief (Stage 1: Researcher)

Roadmap entry (exact, extracted from
`~/workspace/user/files/60_Day_Data_Analytics_AI_GitHub_Project_Roadmap_0_4qxt.pdf`,
"E-commerce & Customer Experience" cluster): "DAY 52 | E-commerce Product
Recommendation Engine — Problem / analysis: Recommend related items with a
simple collaborative or content-based method and offline validation.
GitHub deliverable: Recommendation demo and precision@k results." The
cluster-level lines after Day 54 read "Core skills: Recommenders,
clustering, NLP, churn modeling / Suggested data: UCI Online Retail;
public reviews and e-commerce datasets" — they cover Days 52–54 jointly,
not Day 52 alone. One lean verification pass, 2026-12-29. Unlike the
Day 51 brief, the download itself was verified here (to `/tmp` only, at
the orchestrator's instruction); no project code was built and nothing
was pushed.

## Candidate evaluation (licence first, verified 2026-12-29)

| Candidate | Licence (primary record / best available) | Access / fit | Verdict |
|---|---|---|---|
| **Online Retail II (UCI 502, Chen 2012, DOI 10.24432/C5CG6D)** | **CC BY 4.0** — UCI record `https://archive.ics.uci.edu/dataset/502/online+retail+ii` (citation, creator Daqing Chen, 1,067,371 instances and file list read directly from the page; the fetched page text truncated immediately after the DOI heading, before the licence section, so the CC BY 4.0 statement was corroborated against multiple independent citations of this exact record/DOI, and UCI's standard per-dataset licence section — see Known gaps). Attribution: Chen (2012) + DOI. | Public zip, no key/account: `https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip` — **download verified** (below). Real invoice lines with customer IDs, timestamps, stock codes and descriptions: directly supports collaborative filtering, related-items and temporal offline validation. | **Selected.** |
| Online Retail (UCI 352, Chen 2015, DOI 10.24432/C5BW33) | CC BY 4.0 (licence section read in search extract of the UCI 352 page). | Already the source for Days 10–12 (retail dashboard, inventory forecast, customer segmentation; verified in those folders' `data/README.md`). 541,909 rows, 01/12/2010–09/12/2011. | Rejected: reuse. See overlap warning below — 502's second sheet is essentially this same year. |
| Olist Brazilian E-Commerce (Kaggle, `olistbr/brazilian-ecommerce`) | CC BY-**NC**-SA 4.0 (non-commercial, share-alike), consistently reported from the Kaggle record. | Kaggle account-gated; ~100k orders, 2016–2018. | Rejected: NC-SA licence + account gate (same verdict as Day 50). |
| Amazon reviews (McAuley Lab Amazon Reviews 2023; Amazon Customer Reviews Library) | No CC licence: the McAuley Lab states it is "not in a position to assign a license", research use only; Amazon's own Reviews Library terms grant academic-research use only and bar resale/republication/commercial use. | Huge (571M reviews, 2023 release); review/rating signal, not baskets. | Rejected: licence unclear/research-only + size + off-brief (ratings ≠ purchases). |
| Instacart Market Basket Analysis (Kaggle competition, 2017) | Non-commercial / competition terms (Instacart data-sharing terms; repeatedly reported as non-commercial, no CC BY grant found). | Kaggle-gated, ~3M orders / 200k+ users; ideal next-basket structure but grocery reorder task. | Rejected: NC/unclear licence + gate, despite best task fit. |
| Synthetic generator (seed 42) | n/a | n/a | Not needed — real CC BY 4.0 data passed both gates. Fallback only, labelled `synthetic: true`, if UCI becomes unreachable. |

## Selected dataset facts (verified from UCI page + actual download)

Download verification (2026-12-29, `/tmp` only): first `curl` attempt
returned HTTP 502 (transient gateway error after ~21 s); immediate retry
of the identical URL returned **HTTP 200, 45,622,418 bytes in ~19 s**.
Zip contains exactly one member, `online_retail_II.xlsx`
(45,622,278 bytes, stored essentially uncompressed; UCI page lists
"43.5 MB", i.e. MiB). SHA-256: zip
`572e36277c2390fbfde10664750731e0a86f55e33470d91919085f0408e67bfb`,
xlsx `bcbe73b35f5b7babf197fb0cb983a11f5d9ff929078d4aa53d171b1f2df2e980`.
Coder re-downloads, re-verifies both hashes, and records them in
`data/data_source.json`; a mismatch means investigate and report, never
proceed silently. Capitalised variant `online+retail+II.zip` returns 404
— the lowercase URL above is the only correct one.

- Workbook: 2 sheets, `Year 2009-2010` (525,461 rows,
  2009-12-01 07:45 to 2010-12-09 20:01) and `Year 2010-2011`
  (541,910 rows, 2010-12-01 08:26 to 2011-12-09 12:50); combined
  1,067,371 rows, matching the UCI page. UK-based, registered, non-store
  online retailer, mainly unique all-occasion gift-ware; "many customers
  of the company are wholesalers" (UCI page) — this drives the huge
  basket sizes below and must be stated in every doc.
- Actual header names in the file (differ from the UCI page's variable
  descriptions — code must use the file's): `Invoice`, `StockCode`,
  `Description`, `Quantity`, `InvoiceDate`, `Price`, `Customer ID`,
  `Country`. (UCI page calls them InvoiceNo / UnitPrice / CustomerID;
  cancellation invoices start with `C`, price is in sterling £.)
- Missing values: `Customer ID` missing on 243,007 rows (22.77%),
  `Description` on 4,382 rows (0.41%); all other columns complete.
  5,942 distinct identified customers, 5,305 stock codes, 53,628
  invoices, 43 countries; 91.80% of lines are United Kingdom.
- **Sheet overlap — dedupe is mandatory.** Both sheets contain
  01–09 Dec 2010 (22,523 rows in each; 1,088 invoice numbers appear in
  both). Exact-duplicate rows across the combined frame: 34,335
  (including 6,865 within sheet 1 and 5,268 within sheet 2), leaving
  1,033,036 deduplicated rows. Interaction-level deduplication
  (customer, invoice, stock code) is the primary guard; exact-row
  dedupe is for line counts. Never sum the two sheets naively.
- **Overlap with Days 10–12 — disclose, do not hide.** Dataset 502 is a
  distinct UCI record/DOI from 352 and adds the 2009–2010 year, but its
  `Year 2010-2011` sheet (541,910 rows) is essentially the same
  transactions as UCI 352 (541,909 rows, same retailer, same period)
  that Days 10–12 used. The honest framing: new task (recommendation,
  not dashboard/forecast/segmentation) on a two-year record whose second
  year overlaps earlier days; the roadmap itself suggests UCI Online
  Retail for this cluster. Planner option B, if maximal distinctness is
  preferred: restrict to `Year 2009-2010` before 2010-12-01 only
  (filtered cohort below: 391,850 lines, 4,239 customers, 3,998 items,
  18,192 invoices, fully disjoint from 352) with a 2010-10-01 test
  cutoff (1,832 eligible customers). Researcher recommendation: primary
  = full deduplicated 502 with the overlap disclosed (more history per
  customer, cleaner temporal split); option B documented, planner
  decides and the decision is recorded in `plan.md`.

## Interaction definition and cleaning (verified counts, planner to lock)

Primary interaction = one identified customer bought one product in one
invoice (binary). Cleaning, in order, with counts from the deduplicated
frame: drop cancellation invoices (`Invoice` starts with `C`:
19,104 lines, of which 19,103 have negative quantity); drop
`Quantity <= 0` (3,393 further non-cancellation negative lines; no
zero-quantity lines); drop `Price <= 0` (6,019 non-cancellation lines,
mostly £0 — data errors / free items, not purchases); drop missing
`Customer ID` (anonymous lines cannot be personalised or evaluated);
drop non-product stock codes, operationalised as `StockCode` not
starting with a digit (`POST` 2,122, `DOT` 1,446, `M` 1,421, `C2`,
`BANK CHARGES`, `AMAZONFEE`, gift vouchers, etc. in the raw frame;
letter-suffixed product codes like `85123A`, `79323P` are kept).
Resulting filtered cohort (full 502, deduplicated): **776,577 lines,
5,852 customers, 4,619 items, 36,594 invoices, 480,971 distinct
customer–item pairs (density 1.78%), 766,087 distinct
(customer, invoice, item) basket lines.**

- Cancellations/returns are **excluded, not negative feedback**:
  cancellation lines cannot be reliably matched to original purchases
  (no link field), and a cancelled wholesale order is not evidence of
  dislike. State this; an optional sensitivity may count
  cancelled-item rates descriptively, never as training negatives.
- Quantity is **not** preference strength in the primary model (bulk
  wholesale quantities, max 80,995, reflect resale, not taste); binary
  interaction primary, capped-count confidence
  (`1 + alpha * min(count, cap)`) only inside the ALS variant.
  Price likewise excluded from the primary signal (max £38,970 is an
  outlier/error; median £2.10).
- Basket structure (filtered): distinct items per invoice median 15,
  mean 20.9, p90 46, max 540; only 7.5% single-item baskets. Baskets per
  customer median 3, mean 6.25 (4,234 customers with ≥2, 1,618 with
  exactly 1). Customers per item median 53; 131 items bought by exactly
  one customer. Popularity is concentrated: in the pre-2011-10-01 train
  window the top item (`85123A`) was bought by 1,413 of 5,412 customers
  (26.1%); top-10 items cover 2.4% of customer–item pairs, top-100
  14.5%. **Popularity is therefore a serious competitor, not a straw
  man** — any personalised model that cannot beat it must say so.

## Leakage-safe evaluation design (headline risk: interaction leakage)

Random user–item splits are banned (they leak future purchases into
similarity/popularity and inflate every metric). Primary protocol —
**global temporal cutoff, next-basket prediction**:

- **Test**: train on interactions with `InvoiceDate < 2011-10-01` only
  (648,064 filtered lines, 5,412 customers, 4,497 items); relevant set
  per customer = distinct items in their **first basket on/after
  2011-10-01**. Eligible test customers (first post-cutoff basket +
  pre-cutoff history): **2,119**; mean relevant basket size 26.0 items
  (median 19). Test touched once, after locking.
- **Validation** (all tuning here, never on test): same protocol with
  cutoff 2011-08-01 (train 581,871 lines / 5,117 customers / 4,366
  items; 2,447 eligible; mean basket 25.4). Tune ALS factors/alpha/
  regularisation, item–item shrinkage/neighbour count, and popularity
  variant on validation; lock; refit on the full pre-2011-10-01 train
  window; evaluate test once. (2011-09-01 cutoff — 2,339 eligible — is
  the documented alternative if planner prefers a 3-month test window;
  do not run both and pick the better test score.)
- **Held-out exclusion**: similarity matrices, popularity counts, ALS
  factors, item catalogues, description vocabularies and every other
  fitted artefact are computed from the train window only. No test
  basket, test customer history beyond the cutoff, or post-cutoff item
  may influence any score. Tester includes a leakage-guard test
  (e.g. assert max train date < cutoff in every fitted artefact;
  assert a synthetic post-cutoff-only item never appears in
  recommendations).
- **Candidate pool / repeats**: primary task is next-basket prediction
  *including reorders* — already-bought items stay in the candidate
  pool, because 34.3% of eligible first-basket items are repeats of
  train purchases (wholesale reordering is the business reality;
  excluding owned items would make a third of the relevant set
  unreachable). Report a secondary **new-item-only** slice (relevant =
  items not in train history, owned items excluded from candidates) so
  discovery performance is visible separately. Never mix the two
  definitions in one number.
- **Metrics** (per customer, macro-averaged; K = 5 and 10):
  Precision@K = hits/K; Recall@K = hits/|relevant| (note the ceiling:
  mean |relevant| = 26, so Recall@10 ≤ ~0.38 on average — low recall is
  arithmetic, not failure, and must be explained); NDCG@K with binary
  relevance; HitRate@K as context. Plus **catalog coverage@K** (share
  of train items recommended to anyone) and user coverage, so a
  popularity-only collapse is visible. Customer-level bootstrap 95% CIs
  (1,000 resamples, seed 42) for headline P@10/NDCG@10 differences vs
  popularity. Segment results by train-history length (e.g. 1 basket /
  2–3 / 4+) — aggregate-only reporting hides cold-start failure.
- **Cold start, explicit**: at the 2011-10-01 cutoff, 440 customers in
  the test window have no train history (excluded from eligible
  metrics, counted and reported, served by train-popularity fallback in
  the demo); 4.8% of eligible first-basket items never appear in train
  (unreachable by CF/popularity — they cap achievable recall and are
  reported as such). New-customer path = popularity; new-item path =
  optional description TF-IDF content similarity (vocabulary fitted on
  train descriptions only; 622 items have >1 description variant, max
  4 — use modal description per stock code). Content model is a
  fallback/ablation, not a fourth headline model, unless planner
  promotes it.

## Models (own code, numpy/scipy/sklearn only — no recsys library)

1. **Popularity baseline** (always reported first): rank by distinct
   train customers per item, deterministic tie-break by stock code.
   Variants (line count, recency-decayed) only if validation earns it.
2. **Item–item collaborative filtering**: cosine similarity over
   customer–item binary vectors (train only), shrinkage toward 0 for
   low co-occurrence (tune on validation), keep top-N neighbours per
   item (matrix is 4,497² — store sparse top-neighbours, never a dense
   float64 similarity matrix in committed artefacts); customer score =
   sum of similarities to their train items. This model also powers the
   roadmap's "related items" demo (item → nearest neighbours).
3. **Implicit-feedback matrix factorisation (ALS, own implementation)**:
   confidence-weighted alternating least squares with numpy/scipy
   sparse (Hu–Koren–Volinsky formulation, written from scratch — no
   `implicit`/`lightfm` dependency), factors 16/32/64, alpha and
   regularisation tuned on validation, seed 42, deterministic init.
   TruncatedSVD on the (optionally TF-IDF-weighted) interaction matrix
   is the documented simpler alternative if ALS proves unstable.
   No copied code or published solutions; all implementations original.
- Demo model vs evaluated model: if the Streamlit demo refits on the
  full period for fresher related-items, label it as such and keep
  holdout metrics tied to the cutoff-fitted model. Planner decides;
  the two must never be conflated in README numbers.

## Data size and raw-commit strategy (exact recommendation)

The workbook is 45.6 MB — it breaches the portfolio rule (<1 MB/file,
<5 MB/day) by an order of magnitude and **must not be committed**.
Deterministic gzip of the full workbook is not a fix (xlsx is already
zip-compressed). Recommended strategy, planner to lock:

- `.gitignore` the downloaded zip/xlsx (`data/raw/*.zip`,
  `data/raw/*.xlsx`); pipeline fetch (stdlib `urllib`/`zipfile`) from
  the verified URL with SHA-256 verification against
  `data/data_source.json` (URL, DOI, licence, hashes, row counts,
  `synthetic: false`) — Days 10–12 precedent for this exact source
  family.
- Commit a **minimal derived interaction extract** as the offline
  cache, partitioned by calendar quarter so every file is <1 MB:
  `data/raw/interactions_2009Q4.csv.gz` … `interactions_2011Q4.csv.gz`
  (columns `customer_id,invoice,invoice_date,stock_code`, distinct
  basket lines, sorted, deterministic gzip mtime=0). Measured on the
  verified download: 9 files, 113,840–475,873 bytes each,
  **2,810,147 bytes total**, 766,087 rows. Label it honestly in
  `data/README.md` as a derived extract (not the raw workbook), with
  the regeneration command; live fetch must regenerate it
  byte-identically (Day 50 deterministic-gzip pattern).
- Budget the rest of `data/` to stay under 5 MB total: item catalogue
  (stock code + modal description + train popularity, ~4.6k rows),
  processed metric/segment tables (small), and demo recommendations
  for a bounded sample of customers — full top-10 lists for all 5,852
  customers × 3 models would eat the budget; commit full lists only as
  deterministic gzip if measured <1 MB, else sample + regenerate.
  Planner sets the exact table list with a size budget per table;
  orchestrator validate enforces <1 MB/file and <5 MB/day.
- If the extract strategy is rejected in planning, fallback is
  Days 10–12 style: raw gitignored and regenerated by download, only
  `data_source.json` + processed tables committed, offline mode then
  requires one prior fetch — say so plainly in the README. Never split
  a gzip blob into arbitrary chunks and never request a data-size
  exemption for a 45 MB file.

## Dependencies (pinned; check Day 51 verbatim)

Day 51 `requirements.txt` verbatim (Python 3.12.3): `pandas==3.1.1`,
`numpy==2.5.5`, `matplotlib==3.11.2`, `plotly==7.1.0`,
`streamlit==1.67.0`, `requests==2.34.2`, `pytest==9.2.0`,
`pytest-cov==7.1.0`, `jupyter==1.1.1`, `nbformat==5.11.1`,
`scikit-learn==1.9.1`, `scipy==1.18.1`. **One justified addition**:
`openpyxl==3.1.5` — required by pandas to read the `.xlsx` workbook,
absent from Day 51's pins (verified: not installed in the Day 51 venv),
and pinned at exactly the version Days 10–12 verified for this same
UCI workbook format. Coder installs and verifies it in the Day 52 venv
before handoff. No `implicit`, `lightfm`, `surprise` or other recsys
library; ALS/item–item are own code on numpy/scipy. Day 51 lesson
applies: never record environment `*_version` rows in byte-compared
processed tables (or normalise them in the offline test from the start).

## Caveats for every doc

Implicit purchase ≠ preference (wholesale reorders, gifts, and
stockpiling all look identical; no ratings, clicks, views, returns
reason, stock-outs or exposure data — unpurchased ≠ disliked, and
items never shown could never be bought). One UK gift-ware retailer,
2009–2011, mostly wholesalers with median 15-item baskets — not a
consumer storefront and not current. Offline precision@k on a temporal
holdout is **not** online uplift: no A/B test, no position bias, no
revenue claim is possible; popularity/seasonality (Christmas gift-ware)
confound the Oct–Dec test window and must be named. 22.77% of lines are
anonymous and excluded, so results describe identified customers only.
Not a production recommender. Attribution: Chen, D. (2012). Online
Retail II [Dataset]. UCI Machine Learning Repository.
https://doi.org/10.24432/C5CG6D — CC BY 4.0.

## Known gaps

- Licence text: the fetched UCI 502 page truncated before its licence
  section; CC BY 4.0 is corroborated by multiple independent citations
  of DOI 10.24432/C5CG6D and UCI's standard licence section, but the
  planner/publisher should visually confirm the licence footer on the
  live UCI page before push and record that check.
- First download attempt returned HTTP 502 before succeeding on retry;
  coder fetch code needs retry-with-backoff and must fail loudly on
  hash mismatch, not silently fall back to synthetic.
- Whether planner adopts full-502 (researcher recommendation) or
  disjoint sheet-1-only option B is open; all headline counts above are
  for full deduplicated 502 unless stated.
