# Checkpoint — Stage 2 Planner (Day 54, 2026-12-31)

Produced: `plan.md` (only file besides this checkpoint; no code built,
no data downloaded, nothing pushed). Plan mirrors Day 53 structure/
gates (file tree, src/tests layout, 5 charts, docs/methods_and_caveats.md,
outputs/insights_summary.md, screenshots/dashboard.png, LICENSE,
.pre-commit-config.yaml, both requirements.txt copies); 10 brief-vs-plan
differences are listed at the top of `plan.md` and plan wins.

Roadmap deviation locked and documented: suggested data was UCI Online
Retail / public reviews; Online Retail (352/502) has no review text or
ratings, so plan uses **Women's E-Commerce Clothing Reviews (Kaggle
`nicapotato` v1, 2018-02-03, CC0: Public Domain read directly on the
Kaggle record; not UCI — UCI 359 is News Aggregator)**. Download route
order locked: (1) AWS S3 mirror
https://sagemaker-sample-files.s3.amazonaws.com/datasets/tabular/womens_clothing_ecommerce/Womens_Clothing_E-Commerce_Reviews.csv
(no-auth, up to 3 attempts); (2) Kaggle endpoint
https://www.kaggle.com/api/v1/datasets/download/nicapotato/womens-ecommerce-clothing-reviews
once, no auth, **only on route-1 transport failure**. Stop-and-report
(no silent switch) if both routes fail or assertions fail (rows ≠
23,486, column mismatch, invalid Rating/Recommended, >20% empty text,
Division >5 / Department >10 / Class >30). **UCI Recipe Reviews 911
(CC BY 4.0, DOI 10.24432/C5FG95) and synthetic text are NOT
pre-authorised** — either needs a new coordinator/Victor-approved plan;
no Kaggle credentials to be created. First fetch pins SHA-256 + bytes +
route/URL in `data_source.json` (`synthetic: false`); later fetch/
offline mismatch = stop. Raw saved as
`data/raw/womens_clothing_reviews.csv`, **gitignored by exact path**
(expected multi-MB; committed budget <1 MB/file, data/ <5 MB, target
≤1 MB); orchestrator validator walks `data/` ignoring `.gitignore`, so
coder adds a day-54-only named-file data-size exemption in
`agents/orchestrator.py` (Day 31/32 precedent) — the one planned change
outside the day folder besides root README/CHANGELOG. Offline modes
locked: default cache-if-hash-matches else fetch; `--offline` never
writes `data_source.json`; `--fetch` stops if new hash ≠ pin. Full
offline byte-compare mandatory where raw exists (coder/tester),
`skipif` with reason in fresh CI; fixture determinism always runs.

Design locked in plan: corpus = non-empty Review Text (expected 845
empty of 23,486, coder recounts); title-only excluded from text
analysis; missing category → `Unknown`; `Initmates` → `Intimates` in
processed/display only; duplicates counted, never deduped. Deny-list
(tested): text features from Review Text only — Rating, Recommended
IND, Positive Feedback Count, Title, Age, Clothing ID, categories,
row_index never features; no `recommend*` in lexicon. No supervised
TF-IDF classifier (brief left it to planner; descriptive full-corpus
analysis, no train/test claim). Lexicon: original lists in
`text_features.py`, ≥80 words/polarity, disjoint, published in
`lexicon_terms.csv`, authored before validation and **never tuned
against rating labels afterwards**; scorer exact (base weight 1.0,
negators flip next hit within 3 tokens, intensifiers ×1.5 /
diminishers ×0.5 within 2 tokens, label by sign, tie/no-hit =
neutral). Rating bands locked 1–2★ negative / 3★ mixed separate /
4–5★ positive. Validation vs rating bands (primary) and Recommended
IND (secondary): accuracy with neutral = incorrect, coverage + covered
accuracy beside it, 2×3 confusion, per-class P/R/F1, macro-F1,
balanced accuracy, **majority baselines (always-positive,
always-recommend) beside every accuracy**; below-baseline accuracy
stated plainly if it occurs (~77.5% 4–5★ / ~82% recommend skew,
secondary-source, coder recounts). Disagreement cells counted with
capped examples; 3★ analysed separately. Themes: **joint** KMeans
(not separate polarity clustering — avoids tautological theme ratings,
keeps 3★ in fitting), TF-IDF exact (own tokeniser/stopwords with
negators retained, ngram 1–2, min_df 5, max_df 0.40, max_features
4000, sublinear, L2), **k = 10 locked a priori**, seed 42, n_init 10;
sweep k ∈ {6,8,10,12} diagnostic only (inertia, silhouette on 4,000
subsample seed 42, cluster-share range), low silhouette published as
measured. Theme IDs relabelled by size desc / top-term tie-break;
labels authored two-pass in `THEME_LABELS` with checkpoint
justification, pipeline fails on unlabelled theme, tester coherence-
checks labels vs top terms/examples. Per-theme audit: top 10 terms,
n/share, mean rating, band + lexicon shares, % recommended, 3 examples
(centroid-closest overall / 4–5★ / 1–2★), Division/Department/Class
split, thin-cell flags (n < 100). Term contrast: document-frequency
log-odds 4–5★ vs 1–2★, min df 100, top 15/direction with counts.
Priority cells: theme × Department, n ≥ 100, concern top 10 by 1–2★
share, strength top 10 by % recommended, locked tie-breaks. Action
findings ≥3 concern + ≥2 strength in evidence → suggested action →
caveat format, no causal/revenue/returns/churn claim. Example reviews
≤36 rows, text ≤240 chars, title ≤80, truncation flagged, no Age/
Clothing ID; full corpus never committed. Deliverables exact: 58-file
tree (57 committed + gitignored raw), src modules text_features /
themes / metrics / data_pipeline / make_charts / app, 15 processed
CSVs with columns named in plan §6 (no 16th without plan change), 5
named charts each sourced from named processed CSVs, ~14-cell notebook
(processed CSVs only, no refit), Streamlit 5 tabs with theme explorer
(category + theme filters over precomputed tables, filter scope stated
on-tab, no fake cross-filtering, no live text scoring). Determinism:
seed 42, stable sorts + explicit tie-breaks, never `argpartition`,
floats 6 dp, offline rebuild byte-identical, no *_version/runtime/
timestamp rows in byte-compared tables. Deps = Day 53 pins verbatim
(`requests` kept for consistency, fetch is stdlib); no new dependency,
no NLTK/VADER/transformers. Gates: black/ruff/mypy clean from inside
day folder, pytest coverage ≥30 floor (one figure recorded, app.py via
smoke), pipeline + pytest <10 min, Streamlit smoke ≥8502 + real
screenshot <1 MB, hand-validation = accuracy + baseline from confusion
CSV, theme-share/weighted-mean identity, 3 manual lexicon scorings;
orchestrator validate 11/11; root README/CHANGELOG spec. §8 success
checklist: 21 items.

Known gaps: raw file not downloaded in stages 1–2, so byte size,
SHA-256, and all distribution stats (845 empty texts, ~82% recommend,
category cardinalities, Trend thinness) are secondary-source
expectations for the coder to recount under the §2.2 assertions; CC0
grant is the Kaggle uploader's over anonymised data from an unnamed
retailer ("Anonymous but real source") and S3-mirror byte-identity to
Kaggle v1 is unverifiable beyond row/schema assertions + pinned hash —
publisher re-checks the live Kaggle licence line at push, stop if
changed; lexicon accuracy may land below the majority baseline (a
finding, pre-registered reporting); themes may come out product-shaped
rather than attribute-shaped with low silhouette (audit fields + term
contrast carry the action content; labels must match top terms).

Next role first step: coder scaffolds the day folder per plan §3,
creates the venv with Day 53 pins verbatim, fetches via the §2.1 route
order (S3 first), pins SHA-256, asserts the §2.2 schema/counts, and
adds the orchestrator day-54 data-size exemption — stopping and
reporting on any §2.1 trigger instead of switching datasets.
