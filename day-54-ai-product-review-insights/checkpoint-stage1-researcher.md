# Checkpoint — Stage 1 Researcher (Day 54, 2026-12-31)

Produced: `research_brief.md` in the newly created
`day-54-ai-product-review-insights/` (slug matches prior-day
convention, e.g. `day-53-customer-churn-prediction/`; only file
besides this checkpoint; no code built, **no data downloaded** per
brief, nothing pushed).
Verified: Women's E-Commerce Clothing Reviews selected — it is a
**Kaggle** dataset, not UCI (UCI 359 is News Aggregator, verified in
search extract). Licence **CC0: Public Domain read directly on the
Kaggle record** https://www.kaggle.com/datasets/nicapotato/womens-ecommerce-clothing-reviews
(fetched text: "**License:** CC0: Public Domain", "**Version:** 1",
"**Updated:** 2018-02-03T19:59:19.153Z"; anonymised retailer,
company references replaced with "retailer"; Acknowledgements:
"Anonymous but real source" — provenance caveat disclosed in brief).
Corroborated by AWS SageMaker Examples docs, verbatim: "The Women's
E-Commerce Clothing Reviews dataset has been made available under a
Creative Commons Public Domain license. A copy of the dataset has
been saved in a sample data Amazon S3 bucket." Download (primary,
no-auth, AWS-documented plain curl):
https://sagemaker-sample-files.s3.amazonaws.com/datasets/tabular/womens_clothing_ecommerce/Womens_Clothing_E-Commerce_Reviews.csv
(underscores; Kaggle filename uses spaces). Fallback Kaggle endpoint
https://www.kaggle.com/api/v1/datasets/download/nicapotato/womens-ecommerce-clothing-reviews
— auth requirement conflicting in secondary sources, treat as
unverified; no Kaggle credentials to be created. Schema from record:
23,486 rows × 10 variables (`Clothing ID`, `Age`, `Title`,
`Review Text`, `Rating` 1–5, `Recommended IND`, `Positive Feedback
Count`, `Division Name`, `Department Name`, `Class Name`) plus a
leading index column in the CSV as distributed. Secondary-source
expectations for coder to recount (NOT verified from file): 845
empty review texts, ~82% recommend / ~77.5% 4–5★ (majority baseline
must sit beside every accuracy), Title missing ~3,810, category
missing ~14 rows, Division 3 / Department 6 (Trend thin, ~119) /
Class 20 values, `Initmates` typo in source, Age 18–99, Positive
Feedback 0–122, no date/price/reviewer ID. Raw CSV byte size
unverified (not downloaded) but certainly >1 MB → gitignore raw with
SHA-256 pinned in `data_source.json`, committed processed/example
tables each <1 MB, day total <5 MB. Brief locks NLP honesty:
lexicon ceiling ~0.62 (Day 5), validate vs rating bands locked in
advance (1–2★ negative, 4–5★ positive, 3★ mixed/separate),
`Recommended IND` as second label, publish accuracy + confusion +
per-class/macro-F1 + majority baseline, rating-vs-text disagreement
reported as a finding with counts; leakage deny-list (Rating /
Recommended / Positive Feedback never features; duplicate-text
grouping if a TF-IDF classifier comparator is planned); themes
auditable (top TF-IDF terms, n/share, mean rating, % recommended,
2–3 example reviews, department/class split with thin-cell flags),
clustering seed 42 with overlap/silhouette reported honestly;
action findings tied to counted theme×category cells, no causal or
revenue claims; own-code lexicon + sklearn only, no NLTK/VADER/
transformers. Overlap: Day 5 = lexicon sentiment on comments (Day 54
= theme extraction by category with built-in rating ground truth);
Day 52 = basket recommender; Day 53 = churn risk — Day 54 duplicates
none. Deps: Day 53 pins verbatim, stdlib fetch, no new dependency.
Rejected: UCI Recipe Reviews 911 (CC BY 4.0 read directly on record,
DOI 10.24432/C5FG95, 18,182 rows, text+stars+recipe — **documented
fallback**; weaker: no category hierarchy, `user_name` PII, stars
0 = no rating, 5.8 MB CSV); UCI Sentiment Labelled Sentences 331
(CC BY 4.0 via DOI 10.24432/C57604 citations — **⚠ fetched UCI page
text truncated at the Dataset Files table before the DOI/License
section, licence NOT read directly on the record, Day 52 lesson;
visual footer confirm owed if revived**; also no rating/category +
Day 5 overlap); UCI OpinRank 205 (CC BY 4.0 direct, but 97.5 MB zip,
author names, no rating schema); UCI Drug Reviews 461 (record's own
terms verbatim: research only, "don't use the data for any
commerical purposes", "don't distribute the data to anyone else" —
NC/no-redistribution, rejected despite mirrors claiming CC BY);
Olist (CC BY-NC-SA 4.0); Datafiniti Amazon reviews (CC BY-NC-SA
4.0); Amazon Reviews 2023/IMDb/Yelp (no permissive grant); Online
Retail 352/502 (CC BY but no review text — cannot serve this day).
Known gaps: raw file untouched this stage, so size/SHA/all
distribution stats await coder recount; CC0 grant is the uploader's
over anonymised data from an unnamed retailer (weaker chain than a
UCI DOI — publisher re-checks live licence line before push, stop
if changed); S3 mirror byte-identity with Kaggle v1 unverified
(mitigated by row/schema assertions + pinned hash of fetched bytes +
recorded URL); Kaggle endpoint auth unresolved by design (S3 route
avoids it); roadmap's Online Retail suggestion deviated from for
the no-review-text reason, planner records it.
Next role first step: planner locks in `plan.md` the download-route
order + fallback trigger (S3 → Kaggle endpoint → UCI 911), raw
gitignore + committed-table size budget, rating-band validation
design + majority-baseline reporting, theme/clustering method (one
of KMeans-TF-IDF / NMF) with audit fields per theme, category
levels for theme breakdowns, and file tree.
