# Day 54 — Research brief (Stage 1: Researcher)

Roadmap entry (exact, as handed to this stage): "DAY 54 | AI Product
Review Insights. Problem: Extract frequent positives, negatives, and
themes from publicly available review text. Deliverable: Review theme
explorer and action-oriented findings. Core skills: Recommenders,
clustering, NLP, churn modeling. Suggested data: UCI Online Retail;
public reviews and e-commerce datasets." One lean verification pass,
2026-12-31. **No live data was fetched or downloaded in this stage**
(per brief — that is the coder's job); endpoints and licence text were
verified in fetched page text only, and every number below that comes
from a secondary source is labelled as such for the coder to confirm
against the actual file.

Headline finding: the dataset that actually fits "product review
text + star rating + product category" is the Women's E-Commerce
Clothing Reviews set — but it is **not a UCI dataset, and "359" is not
its id**. UCI 359 is News Aggregator (verified in search extract of
`https://archive.ics.uci.edu/dataset/359/news+aggregator`). The
clothing-reviews set lives on Kaggle (`nicapotato`, version 1, updated
2018-02-03) under **CC0: Public Domain**, read directly on the Kaggle
record (below), and — critically for a no-auth pipeline — AWS
publishes a copy in a public sample-data S3 bucket with a documented
plain-`curl` download. UCI Online Retail (352/502) has no review text
at all, so it cannot serve this day; the roadmap's "public reviews
and e-commerce datasets" clause is the operative suggestion.

## Candidate evaluation (licence first, verified 2026-12-31)

| Candidate | Licence (primary record / best available) | Access / fit | Verdict |
|---|---|---|---|
| **Women's E-Commerce Clothing Reviews (Kaggle `nicapotato/womens-ecommerce-clothing-reviews`, v1, 2018-02-03)** | **CC0: Public Domain — read directly on the Kaggle record** `https://www.kaggle.com/datasets/nicapotato/womens-ecommerce-clothing-reviews`, fetched text: "**License:** CC0: Public Domain", "**Version:** 1", "**Updated:** 2018-02-03T19:59:19.153Z". Corroborated independently by AWS SageMaker Examples docs: "The Women's E-Commerce Clothing Reviews dataset has been made available under a Creative Commons Public Domain license. A copy of the dataset has been saved in a sample data Amazon S3 bucket." Caveat: Acknowledgements on the record read only "Anonymous but real source" — the CC0 grant is the uploader's, and the underlying retailer is anonymised (company references replaced with "retailer"). That provenance chain is weaker than a UCI DOI record; it is disclosed, not hidden (see Known gaps). | 23,486 rows × 10 variables (Kaggle record, verbatim below): review Title + Review Text, Rating 1–5, Recommended IND, Division/Department/Class Name, Clothing ID, Age, Positive Feedback Count. Exactly the text + rating + category triangle this day needs. Download without auth via the AWS S3 mirror (below); Kaggle's own endpoint is the fallback. | **Selected.** |
| Recipe Reviews and User Feedback (UCI 911, donated 2023-10-23, DOI 10.24432/C5FG95) | **CC BY 4.0 — read directly on the UCI record**, licence section verbatim: "This dataset is licensed under a Creative Commons Attribution 4.0 International (CC BY 4.0) license. This allows for the sharing and adaptation of the datasets for any purpose, provided that the appropriate credit is given." Attribution: Ali, Matuszewski, & Czupyt (2023), https://doi.org/10.24432/C5FG95 | Public UCI download, no auth. 18,182 instances, 15 features: comment `text`, `stars` 1–5 (**0 = no rating given** — a trap), recipe name/code, timestamps, thumbs up/down — but also `user_id`/`user_name` (PII to drop/hash, never publish) and no category hierarchy (grouping is by individual recipe, top-100 list). CSV is 5.8 MB per the record, so raw would be gitignored anyway. Recipes are a weaker "product" story than clothing SKUs with department/class. | **Documented fallback** if the Kaggle/S3 route fails or Victor prefers a UCI DOI source. Not selected: weaker category structure + PII fields + 0-star trap. |
| Sentiment Labelled Sentences (UCI 331, Kotzias 2015, DOI 10.24432/C57604) | CC BY 4.0 per independent citations of this exact DOI (e.g. "Dimitrios Kotzias. Sentiment Labelled Sentences. UCI Machine Learning Repository (2015)… https://doi.org/10.24432/C57604 … Original terms: CC-BY-4.0"). **⚠ Licence-footer truncation (Day 52 lesson): the fetched UCI page text for 331 ended at the Dataset Files table (84 of 84 lines) before any DOI/License section, so the licence could NOT be read directly on the record in this pass** — it rests on the DOI citations above. Anyone reviving this candidate must visually confirm the footer on the live page first. | Public zip, no auth: `https://archive.ics.uci.edu/static/public/331/sentiment+labelled+sentences.zip` (URL as cited in search extract). 3,000 sentences (500 pos + 500 neg × IMDb/Amazon/Yelp), files 83.3/59.9/56.9 KB. But: binary sentence labels only — **no star rating, no product, no category** — so no rating-vs-text validation and no themes-by-category, and it duplicates Day 5's sentiment-classification shape. | Rejected: no rating/category fields + Day 5 overlap, despite clean licence. |
| OpinRank Review Dataset (UCI 205, Ganesan & Zhai 2011, DOI 10.24432/C5QW4W) | **CC BY 4.0 — read directly on the UCI record** (same verbatim licence sentence as 911). | ~259,000 hotel + ~42,230 car reviews, but the single file `OpinRankDataset.zip` is **97.5 MB**, fields include author names, and there is no clean star-rating/category schema on the record. Disproportionate for one day and blows the data-size rule by ~20×. | Rejected: size + author-name PII + no rating schema. |
| Drug Reviews (Druglib.com) (UCI 461, donated 2018-10-01) and sibling Drugs.com set | **Restrictive — read directly on the UCI 461 record**, verbatim: "When using this dataset, you agree that you 1) only use the data for research purposes 2) don't use the data for any commerical purposes 3) don't distribute the data to anyone else 4) cite us". That is a non-commercial, no-redistribution grant sitting on top of whatever UCI footer licence applies — the stricter terms govern. (Some mirrors claim CC BY 4.0; that cannot override the record's own usage policy.) | Text + 10-star rating + condition/drug fields would fit mechanically, but the terms forbid committing/redistributing the data in a public portfolio repo, and patient drug reviews are off-brief for product insights. | Rejected: NC + no-distribution terms. |
| Olist Brazilian E-Commerce (Kaggle `olistbr/brazilian-ecommerce`) | **CC BY-NC-SA 4.0** (non-commercial, share-alike), consistently reported from the record and derivatives, e.g. "released by Olist under CC BY-NC-SA 4.0… attribution required, non-commercial use only, share-alike". | ~100k orders with review scores/comments + categories; Portuguese review text; Kaggle-gated. Same verdict as Days 50/52. | Rejected: NC-SA licence. |
| Consumer Reviews of Amazon Products (Datafiniti, Kaggle) | **CC BY-NC-SA 4.0** per dataset metadata extracts ("Consumer Reviews of Amazon Products … CC BY-NC-SA 4.0"). | 34k+ Amazon product reviews with rating + text + product info — good mechanical fit, NC licence kills it. | Rejected: NC-SA licence. |
| Amazon Reviews 2023 (McAuley Lab) / IMDb / Yelp polarity corpora | No permissive grant: McAuley Lab is "not in a position to assign a license", research use (Day 52 brief); IMDb/Yelp corpora are academic/non-commercial terms. | Huge or gated; no CC BY/CC0. | Rejected: licence. |
| UCI Online Retail (352) / Online Retail II (502) | CC BY 4.0 (Day 52 brief; 502 footer-confirm debt noted there). | **No review text, no ratings** — invoice lines only. Cannot extract review themes. Already used Days 10–12 and 52. | Rejected: wrong data type for this day. |
| Synthetic generator (seed 42) | n/a | n/a | Not needed — real CC0 data passed. Fallback only, labelled `synthetic: true`, if both download routes fail. |

## Selected dataset facts (verified from records; file itself NOT downloaded)

**Canonical record:** https://www.kaggle.com/datasets/nicapotato/womens-ecommerce-clothing-reviews
— Creator `nicapotato`, **License: CC0: Public Domain**, Version 1,
Updated 2018-02-03. Context (record, verbatim substance): "Because
this is real commercial data, it has been anonymized, and references
to the company in the review text and body have been replaced with
'retailer'."

**Download routes (planner locks order; coder verifies, records SHA-256):**

1. **Primary, no-auth:** AWS SageMaker sample-data mirror, documented
   in AWS's own examples with a plain curl:
   `https://sagemaker-sample-files.s3.amazonaws.com/datasets/tabular/womens_clothing_ecommerce/Womens_Clothing_E-Commerce_Reviews.csv`
   (note underscores in the S3 filename vs spaces in the Kaggle
   filename `Womens Clothing E-Commerce Reviews.csv`). AWS states it
   is "a copy of the dataset" from the Kaggle source under the same
   Creative Commons Public Domain licence.
2. **Fallback:** Kaggle public-dataset endpoint
   `https://www.kaggle.com/api/v1/datasets/download/nicapotato/womens-ecommerce-clothing-reviews`
   (pattern: `api/v1/datasets/download/<owner>/<slug>`). Evidence on
   whether this needs auth is **conflicting** in secondary sources
   (recent tests report public datasets downloading with no account/
   token; older guides say downloads return 403 without a token) —
   treat it as unverified until the coder tries it. No Kaggle
   credentials are to be created or stored for this day; if both
   routes fail, fall back to UCI 911 (above), do not improvise a
   scrape of some third-party mirror.
3. Whichever route succeeds: assert **23,486 rows**, the 10 variables
   below (plus a leading index column, `Unnamed: 0`, in the CSV as
   distributed — secondary sources show shape (23486, 11) read
   without `index_col`, (23486, 10) with it), record byte size +
   SHA-256 in `data/data_source.json` with `synthetic: false`, the
   CC0 licence, and which URL was actually used. A row-count or
   schema mismatch means stop and report, never proceed silently —
   the mirror could in principle diverge from Kaggle v1.

**Schema (Kaggle record, verbatim definitions):** `Clothing ID`
(integer categorical, specific piece reviewed), `Age` (reviewer age),
`Title` (review title), `Review Text` (review body), `Rating`
(ordinal 1 Worst – 5 Best), `Recommended IND` (1 = recommended,
0 = not), `Positive Feedback Count` (other customers who found the
review positive), `Division Name` (high-level division),
`Department Name`, `Class Name`.

**Expected shape of the data (secondary sources — coder confirms
every figure from the file before anything is published):**

- **Positivity skew is the central statistical fact:** ~77.5% of
  ratings are 4–5 stars and ~82% of reviews recommend the item
  (multiple secondary analyses; one cleaned analytic set: 18,538
  recommended / 22,639 = 81.89%). Any "accuracy" headline without
  the majority-class baseline next to it is meaningless here.
- **Missing text:** 845 records have no review text (→ 22,641 with
  text); Title is missing far more often (~3,810 per one published
  summary); Division/Department/Class missing in ~14 rows each.
  Coder recounts; the pipeline must count and disclose exclusions,
  never silently drop.
- **Categories:** Division 3 values (incl. the source's own typo
  `Initmates` — preserve or normalise explicitly and say which),
  Department 6 values (Tops/Dresses/Bottoms/Intimate/Jackets/Trend;
  Trend is small, ~119 reviews in one analysis — thin-cell caution),
  Class 20 values. Clothing ID ~1.2k distinct pieces.
- **Ranges:** Age 18–99, Rating 1–5, Positive Feedback Count 0–122
  (per a Hugging Face mirror's column stats). Review Text length
  roughly 9–508 characters.
- **No date, no price, no size purchased, no reviewer ID.** No time
  trend, no basket, no repeat-customer analysis is possible; do not
  invent one. Age is the only reviewer attribute.

**Size / raw-commit strategy:** the raw CSV was not downloaded in
this stage, so its exact byte size is **unverified**; at 23,486
reviews averaging a few hundred characters of text it will
certainly exceed the 1 MB-per-file commit rule (expect multi-MB).
Plan accordingly: **raw CSV gitignored** (exact filename listed in
`.gitignore`, regenerable by the fetch step from the URL above,
SHA-256 pinned in `data/data_source.json`), and everything
committed — processed theme/category/validation tables, capped
example-review extracts — kept **each file < 1 MB, day total < 5 MB**
per the portfolio data rule. If the coder finds the raw file is
somehow < 1 MB, committing it becomes an option for the planner to
revisit; do not assume it.

## NLP honesty constraints (planner locks, coder obeys)

- **Lexicon sentiment has a known ceiling: ~0.62 accuracy** (Day 5
  lesson, carried into this brief). A hand-built lexicon scorer is a
  transparent baseline, not a sentiment oracle. It must be
  **validated against the rating labels** and the result published
  honestly: accuracy **and** confusion matrix, per-class
  precision/recall/F1, macro-F1, and the majority-class baseline
  (~82% recommend / ~77% 4–5★) printed beside every accuracy figure.
  If lexicon accuracy lands below the majority baseline, say so
  plainly — with this skew it very plausibly will, and that is a
  finding about accuracy as a metric, not a bug to tune away.
- **Rating bands define the validation labels, locked in advance:**
  1–2★ = negative, 4–5★ = positive, **3★ = mixed/neutral, analysed
  separately, never forced into either class** to inflate scores.
  `Recommended IND` is a second, related-but-distinct label
  (rating↔recommend correlation ~0.79 per secondary analysis);
  report agreement with both, and treat **rating-vs-text
  disagreement as a finding** (e.g. glowing text with 2★, complaint
  text with 5★, the 3★ recommend/not split), with counted examples —
  not as noise to delete.
- **Leakage deny-list:** `Rating`, `Recommended IND`, and
  `Positive Feedback Count` are labels/outcomes, never text-model
  features. If a supervised TF-IDF classifier is included as a
  comparator (planner's call), split must group by exact duplicate
  review text (and consider grouping by `Clothing ID`) so identical
  text cannot sit on both sides; tune on train/validation only.
- **Themes must be auditable, not vibes:** every theme/cluster ships
  with (a) its top TF-IDF terms, (b) review count and share,
  (c) mean rating and % recommended with cell counts, (d) 2–3 short
  example reviews a reader can check, and (e) breakdown by
  Department/Class where cell sizes allow (flag thin cells, e.g.
  Trend). Clustering (sklearn KMeans on TF-IDF, or NMF topics —
  planner locks one) runs with fixed seed 42; report cluster sizes
  and a stability/overlap caveat: clothing reviews discuss fit,
  fabric and style in the same breath, so clusters will overlap —
  a low silhouette score, if that is what the data gives, is
  reported, not hidden or re-seeded until it looks nice.
- **Frequent positives/negatives** come from term statistics split
  by rating band (e.g. log-odds or TF-IDF contrast between 1–2★ and
  4–5★ text), with counts — not from cherry-picked quotes. Stopword
  handling and any domain stopwords (e.g. "dress", "top" appearing
  everywhere) must be listed in code/docs so term lists are
  reproducible.
- **Action-oriented findings** tie each recommendation to a counted
  theme × category cell ("in Department X, theme Y appears in N
  reviews averaging Z★") with an owner-style next step (sizing
  guidance, fabric description, photo accuracy…) and an explicit
  "association in these reviews, not proven cause" qualifier. No
  causal claims, no revenue/returns numbers — none exist in the data.
- **No new NLP dependency:** no NLTK/TextBlob/VADER download, no
  transformers/LLM calls. Own-code lexicon (authored in the repo,
  auditable in one file, Day 5 style) + sklearn TF-IDF/clustering
  from the existing pinned set.

## Overlap with prior days (why this is not a duplicate)

- **Day 5 (social-media sentiment):** lexicon scorer + human-labelled
  validation on YouTube comments. Day 54 reuses the *honesty
  discipline* (and the ~0.62 ceiling expectation) but the object is
  different: product-review **theme extraction by category** with
  rating/recommend labels as built-in ground truth — no manual
  labelling sample needed, and the deliverable is a theme explorer
  with action findings, not a sentiment gauge.
- **Day 52 (recommender):** Online Retail II baskets, precision@k.
  Day 54 has no baskets or user IDs and recommends nothing; the
  "recommenders" skill in the 52–54 block was Day 52's.
- **Day 53 (churn):** telecom churn risk. Day 54's only link is
  thematic (dissatisfaction themes as a churn *input* a business
  could watch); no churn label, no risk model. Do not dress theme
  shares up as churn prediction.

## Dependencies (pinned; match Day 53)

Day 53 `requirements.txt` verbatim (Python 3.12.3): `pandas==3.1.1`,
`numpy==2.5.5`, `matplotlib==3.11.2`, `plotly==7.1.0`,
`streamlit==1.67.0`, `requests==2.34.2`, `pytest==9.2.0`,
`pytest-cov==7.1.0`, `jupyter==1.1.1`, `nbformat==5.11.1`,
`scikit-learn==1.9.1`, `scipy==1.18.1`. Fetch via stdlib `urllib`
(no Kaggle SDK, no new runtime dependency). Deterministic-output
rules from Days 50–53 apply: fixed seeds, stable sorts with explicit
tie-breaks (term/cluster rankings especially), no environment
`*_version` rows in byte-compared processed tables.

## Caveats for every doc

One anonymised women's-clothing retailer, one undated snapshot
(uploaded 2018; review dates not in the data), self-selected
reviewers with a strong positivity skew — themes describe *these
reviews*, not the clothing market, not current products, and not
non-reviewing customers. CC0 as granted by the Kaggle uploader;
retailer anonymised, "Anonymous but real source" — cite as:
Women's E-Commerce Clothing Reviews (Kaggle, `nicapotato`, v1,
2018), CC0: Public Domain, https://www.kaggle.com/datasets/nicapotato/womens-ecommerce-clothing-reviews
— credit given voluntarily since CC0 does not require it. Age is
self-reported; `Initmates` is the source's spelling. Offline theme
shares are descriptive; nothing here estimates return rates, sales
impact, or churn.

## Known gaps

- **Raw file not downloaded in this stage** (by instruction): exact
  byte size, SHA-256, and every secondary-source statistic above
  (845 empty texts, ~82% recommend, category cardinalities, ranges)
  are **unverified until the coder fetches and recounts**. The
  brief's schema/licence claims rest on the Kaggle record and AWS
  docs read directly; the distribution claims do not.
- **Provenance chain:** CC0 grant is by the Kaggle uploader of
  anonymised commercial data from an unnamed retailer
  ("Anonymous but real source"). This is materially weaker than a
  UCI DOI record (911 fallback). Publisher re-checks the live
  Kaggle licence line at push; if it has changed, stop and escalate
  rather than pushing.
- **Mirror divergence risk:** the AWS S3 copy is asserted by AWS to
  be a copy of the Kaggle dataset; byte-identity with Kaggle v1 is
  unverified (and unverifiable without Kaggle access). Mitigation:
  row/schema assertions + pinned SHA-256 of whatever was actually
  fetched, with the used URL recorded.
- **Kaggle endpoint auth:** conflicting secondary evidence (above);
  the S3 route exists precisely so this does not block the day.
- **UCI 331 licence footer truncated** in fetched text (flagged in
  the table) — only matters if that rejected candidate is revived.
- Roadmap suggested UCI Online Retail first; deviation reasoned
  above (no review text exists in it). Planner records the
  deviation in `plan.md`.
