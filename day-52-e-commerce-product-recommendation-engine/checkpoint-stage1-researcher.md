# Checkpoint — Stage 1 Researcher (Day 52, 2026-12-29)

Produced: `research_brief.md` (only file besides this checkpoint; no
project code built, nothing pushed; verification download went to
`/tmp/day52-research/` only).
Verified: Online Retail II (UCI 502, Chen 2012, DOI 10.24432/C5CG6D,
CC BY 4.0) selected — page
https://archive.ics.uci.edu/dataset/502/online+retail+ii, download
https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip
verified live 2026-12-29 (first attempt HTTP 502, retry HTTP 200,
45,622,418 B zip, SHA-256
572e36277c2390fbfde10664750731e0a86f55e33470d91919085f0408e67bfb;
single member `online_retail_II.xlsx` 45,622,278 B, SHA-256
bcbe73b35f5b7babf197fb0cb983a11f5d9ff929078d4aa53d171b1f2df2e980).
Workbook: sheets `Year 2009-2010` 525,461 rows + `Year 2010-2011`
541,910 rows = 1,067,371 (matches UCI page), 2009-12-01–2011-12-09,
headers `Invoice, StockCode, Description, Quantity, InvoiceDate,
Price, Customer ID, Country`; Customer ID missing 22.77%, Description
0.41%; 5,942 customers / 5,305 stock codes / 53,628 invoices raw.
Sheets overlap 01–09 Dec 2010 (22,523 rows each, 34,335 exact
duplicates combined → 1,033,036 deduplicated). Filtered interaction
cohort (non-cancellation, Quantity>0, Price>0, customer present,
digit-start stock code): 776,577 lines, 5,852 customers, 4,619 items,
36,594 invoices, 480,971 customer–item pairs (1.78% density), basket
median 15 distinct items (wholesale), top train item bought by 26.1%
of customers — popularity is a serious baseline. Temporal design:
validation cutoff 2011-08-01 (2,447 eligible next-basket customers),
test cutoff 2011-10-01 (train 648,064 lines / 5,412 customers / 4,497
items; 2,119 eligible, mean relevant basket 26.0, 34.3% repeats, 4.8%
unseen items, 440 cold customers in window). Metrics P@K/R@K/NDCG@K
(K=5,10) + catalog coverage, repeats-included primary, new-item slice
secondary; models popularity vs item–item CF vs own-code implicit ALS.
Raw-commit: 45.6 MB workbook gitignored + SHA-verified fetch; commit
quarterly interaction extract (9 deterministic-gzip files measured
113,840–475,873 B each, 2,810,147 B total, 766,087 rows) as offline
cache, rest of data/ budgeted under the 5 MB/day cap. Deps: Day 51
pins verbatim + `openpyxl==3.1.5` (Days 10–12 pin; absent from Day 51
venv, required to read xlsx).
Rejected: UCI 352 (Days 10–12 reuse — and 502's second sheet is
essentially the same 2010–2011 transactions, overlap must be disclosed;
disjoint sheet-1-only option B documented with counts); Olist
CC BY-NC-SA 4.0 + Kaggle gate; Amazon reviews (no licence /
research-only terms); Instacart (non-commercial/competition terms +
gate).
Known gaps: fetched UCI page truncated before its licence section —
CC BY 4.0 corroborated via independent citations of the DOI, planner/
publisher to visually confirm licence footer before push; transient
HTTP 502 on first download (coder fetch needs retry + hash check);
full-502 vs option-B cohort decision left to planner.
Next role first step: planner locks cohort (full deduped 502 vs
option B), cutoffs, cleaning rules, model hyperparameter grids,
processed-table list with size budget, and file tree in `plan.md`.
