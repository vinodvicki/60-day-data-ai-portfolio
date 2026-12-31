# Day 54 — Build plan (Stage 2: Planner)

Source of truth: `research_brief.md` (Stage 1, 2026-12-31). No extra web
searches. If brief and plan disagree, **plan wins**; every difference is
listed here and nowhere silently:

1. **Roadmap deviation (documented, deliberate).** Roadmap entry:
   "DAY 54 | AI Product Review Insights. Problem: Extract frequent
   positives, negatives, and themes from publicly available review
   text. Deliverable: Review theme explorer and action-oriented
   findings. Core skills: Recommenders, clustering, NLP, churn
   modeling. Suggested data: UCI Online Retail; public reviews and
   e-commerce datasets." UCI Online Retail (352) / Online Retail II
   (502) contain invoice lines only — **no review text, no ratings** —
   so they cannot serve this day (Days 10–12 and 52 already used
   them). The operative clause is "public reviews and e-commerce
   datasets". Plan uses **Women's E-Commerce Clothing Reviews**
   (Kaggle `nicapotato`, v1, 2018-02-03, **CC0: Public Domain read
   directly on the Kaggle record**; it is not a UCI dataset and UCI
   359 is News Aggregator — never cite it as UCI). The block's
   recommender skill was Day 52's and churn modelling Day 53's; Day 54
   delivers clustering/NLP theme extraction and recommends nothing
   and predicts no churn.
2. **No supervised TF-IDF classifier comparator** (brief left this to
   the planner). The deliverable is auditable themes plus an honestly
   validated lexicon baseline; a text classifier would duplicate
   Day 5/Day 43 shapes and add duplicate-text grouping burden for no
   new decision. No train/test split exists in this day — all
   analysis is descriptive on the full corpus, and docs must never
   imply held-out performance.
3. **Fallback chain tightened to stop-and-report** (§2.1). The brief
   documented UCI Recipe Reviews 911 and a synthetic generator as
   fallbacks; **neither is pre-authorised**. If both download routes
   fail, or a fetched file fails the schema/row assertions, the coder
   stops and reports to the coordinator. No silent dataset switch, no
   UCI 911 redesign, and **no synthetic review text ever** — fabricated
   reviews would make every theme meaningless.
4. **Raw CSV is gitignored, and the validator needs a named
   exemption.** Raw is multi-MB (exact size unverified until fetch),
   so it cannot be committed under the <1 MB/file rule (§2.3). The
   orchestrator validator walks `data/` without honouring
   `.gitignore` (Day 31/32 precedent), so a day-54-only named-file
   exemption for `data/raw/womens_clothing_reviews.csv` must be added
   to `agents/orchestrator.py` (§7). This is the one planned change
   outside the day folder besides root README/CHANGELOG.
5. **Joint themes, not separate positive/negative clustering**
   (§4.3). One KMeans over all text reviews; positives/negatives are
   read from within-theme polarity (rating-band shares, % recommended,
   lexicon shares) plus a global positive-vs-negative term contrast.
   Separate polarity clustering would make theme mean ratings
   tautological and exclude 3★ reviews from theme fitting.
6. **k = 10 locked a priori** (§4.3). A k sweep is reported as a
   diagnostic only and must not be used to change k after seeing
   theme labels.
7. **`Initmates` normalised to `Intimates`** in processed tables and
   display only; raw bytes unchanged; mapping and affected-row count
   recorded in `data_quality.csv` and `data/README.md`.
8. **Review body only.** `Title` is display metadata in examples,
   never a text feature. `recommend*` words are excluded from the
   lexicon so validation against `Recommended IND` is not inflated by
   the explicit phrase "would recommend".
9. **`requests` kept** in pins for Day 53 consistency although the
   fetch is stdlib `urllib`. No new dependency; no NLTK/TextBlob/
   VADER/transformers/LLM calls anywhere.
10. **Offline rebuild is mandatory locally, skipped in fresh CI**
    (§5, §7): the raw CSV is not in the repo, so `test_offline.py`'s
    full byte-compare runs where the raw file exists (coder/tester)
    and skips with a recorded reason where it does not (CI). The
    fixture-based determinism tests always run.

## 1. Problem, audience, questions

What this project can honestly deliver: for 23,486 anonymised reviews
of one women's-clothing retailer's products (Kaggle snapshot uploaded
2018, review dates not in the data), (a) a transparent lexicon
sentiment scorer validated against the reviewers' own star ratings and
recommend flags, with its accuracy ceiling and disagreement rate
published, not hidden; (b) ten auditable review themes (top TF-IDF
terms, counts, mean rating, % recommended, example reviews, category
split) a merchandising/quality team can inspect; and (c)
action-oriented findings that tie each suggested next step to a
counted theme × category cell. It cannot deliver causal effects,
return/sales impact, current-product advice, or anything about
non-reviewing customers (caveats §2.4, prominent everywhere).

Audience: a merchandising, product-quality, or CX analyst deciding
what to fix or protect first (sizing guidance, fabric description,
photo accuracy, quality checks) and how much to trust automated
sentiment labels on review text.

Questions:
- Q1 (sentiment honesty): How well does a transparent lexicon scorer
  agree with rating bands (1–2★ negative, 4–5★ positive, 3★ mixed
  analysed separately) and with `Recommended IND` — accuracy,
  per-class precision/recall/F1, macro-F1, coverage — **beside the
  majority-class baselines** (~82% recommend, ~77.5% 4–5★ per
  secondary sources, coder recounts)? Where do text and rating
  disagree, and how often?
- Q2 (themes): What ten themes organise the review text, how large is
  each, and how positive/negative is each (mean rating, % recommended,
  rating-band and lexicon shares)?
- Q3 (frequent positives/negatives): Which terms most distinguish
  4–5★ text from 1–2★ text (log-odds with counts), and which
  theme × department cells are the strongest concern/strength cells?
- Q4 (category): How do themes and sentiment distribute across
  Division/Department/Class, and which cells are too thin to read
  (e.g. Department `Trend`, expected ~119 reviews)?
- Q5 (action): For each priority cell, what is the evidence, the
  suggested owner-style next step, and the caveat — with no causal or
  revenue claim?

## 2. Data

### 2.1 Source and download route order (locked; coder verifies)

Canonical record:
https://www.kaggle.com/datasets/nicapotato/womens-ecommerce-clothing-reviews
— creator `nicapotato`, **License: CC0: Public Domain** (read directly
on the record by the researcher), Version 1, Updated 2018-02-03.
Anonymised commercial data; company references replaced with
"retailer"; Acknowledgements: "Anonymous but real source". The CC0
grant is the uploader's over anonymised data from an unnamed retailer
— a weaker provenance chain than a UCI DOI record, disclosed in every
doc; publisher re-checks the live Kaggle licence line at push and
stops if it has changed (§7).

Download routes, in this exact order (stdlib `urllib`, no Kaggle SDK,
no credentials created or stored):

1. **Primary, no-auth:** AWS SageMaker sample-data mirror, documented
   by AWS as a copy of the Kaggle dataset under the same Creative
   Commons Public Domain licence:
   `https://sagemaker-sample-files.s3.amazonaws.com/datasets/tabular/womens_clothing_ecommerce/Womens_Clothing_E-Commerce_Reviews.csv`
   Up to 3 attempts with backoff on network error / HTTP 5xx /
   truncated body.
2. **Fallback, only on route-1 transport failure** (non-200 after
   retries, timeout, truncation): Kaggle public endpoint
   `https://www.kaggle.com/api/v1/datasets/download/nicapotato/womens-ecommerce-clothing-reviews`
   once, no auth. If it returns a zip, extract the single CSV member
   (record its original name, expected
   `Womens Clothing E-Commerce Reviews.csv`). If it returns
   401/403/404, that is final — do not create an account or token.
3. **Stop-and-report triggers (no further improvisation):** both
   routes fail; **or** a fetched file fails any §2.2 assertion (row
   count ≠ 23,486, column set mismatch, invalid Rating/Recommended
   values, >20% empty review text, category cardinality wildly off:
   Division >5, Department >10, or Class >30 distinct values). On any
   trigger the coder stops, records exactly what was fetched (URL,
   HTTP status, bytes, SHA-256, observed schema/rows) in the
   checkpoint, and reports to the coordinator. Switching to UCI 911,
   scraping a third-party mirror, or generating synthetic text all
   require a new plan approved by the coordinator/Victor — they are
   **not** coder discretion.

Whichever route succeeds: save bytes unchanged to
`data/raw/womens_clothing_reviews.csv`, record byte size + SHA-256 +
route + URL actually used in `data/data_source.json` with
`synthetic: false`. There is no pre-known hash to verify against on
first fetch — the first fetch **pins** the hash; every later fetch or
offline run compares against the pin and stops on mismatch (§5).

### 2.2 Schema, cleaning, traps (locked handling)

Expected schema (Kaggle record): `Clothing ID`, `Age`, `Title`,
`Review Text`, `Rating` (1–5), `Recommended IND` (0/1),
`Positive Feedback Count`, `Division Name`, `Department Name`,
`Class Name` — 23,486 rows, plus a leading index column
(`Unnamed: 0`) in the CSV as distributed. Coder asserts: exactly
23,486 data rows; the 10 named columns present (index column allowed,
dropped after asserting it is a 0-based sequence or recording how it
differs); `Rating` ∈ {1,2,3,4,5}; `Recommended IND` ∈ {0,1}.
`row_index` = positional order in the CSV as read (0-based); it is a
join/audit key, never presented as a reviewer or review ID.

Secondary-source expectations the coder recounts and records in
`data_quality.csv` (not hard assertions, except §2.1 triggers): 845
empty review texts; Title missing ~3,810; Division/Department/Class
missing ~14 rows each; ~77.5% ratings 4–5★; ~82% recommended; Age
18–99; Positive Feedback Count 0–122; Division 3 / Department 6
(`Trend` thin) / Class 20 values; ~1.2k distinct `Clothing ID`s.

Locked cleaning rules — count and disclose every exclusion, never
silently drop:

- **Text corpus** = rows whose `Review Text` is non-empty after
  stripping. Empty-text rows are excluded from lexicon/theme
  denominators only; they remain in rating/category counts where the
  field exists, and the exclusion count is printed wherever a
  denominator changes. Title-only rows are still excluded from text
  analysis (difference 8) and counted separately.
- **No dedupe.** Exact duplicate review texts (normalised:
  lowercased, whitespace-collapsed) are counted (rows beyond first,
  groups, groups with conflicting rating bands) and kept — they are
  separate reviews and may carry different ratings/categories.
  Duplicates weighting themes is disclosed as a caveat.
- **Missing category → explicit `Unknown`** in breakdowns, never
  dropped from totals. `Initmates` → `Intimates` (difference 7).
- **No imputation, no outlier clipping.** `Age` is descriptive only
  (age-band rows in `category_summary.csv`, labelled self-reported);
  `Positive Feedback Count` is descriptive only (data-quality
  summary); neither is ever a text feature (§4.1 deny-list).
- **No date, price, size purchased, or reviewer ID exists.** No time
  trend, basket, repeat-customer, or returns analysis; do not invent
  one.

### 2.3 Raw-commit strategy and size budget

Raw CSV is expected multi-MB (>1 MB), so it is **gitignored by exact
path** (`data/raw/womens_clothing_reviews.csv` in `.gitignore`, plus
`data/raw/*.zip` for a Kaggle-route zip) and regenerated by the fetch
step; SHA-256 pin + used URL in `data/data_source.json` are the
provenance record. `.gitignore` must **not** contain a broad `data/`
or `data/raw/*` pattern (validator + Day 1 lesson). If the fetched
raw somehow proves <1 MB, committing it is a coordinator decision,
not coder discretion — report the size and keep the gitignore until
told otherwise.

Committed budget: **every committed file <1 MB; committed `data/`
total <5 MB, target ≤1 MB.** The 15 processed tables (§6) are all
small aggregates; the only text-bearing committed file is
`example_reviews.csv`, capped at 36 rows with review text truncated
to 240 characters and titles to 80 (truncation flagged per row) — the
full text corpus is never committed. Example rows carry no `Age` and
no `Clothing ID` (data minimisation; `row_index` + rating +
department/class suffice for audit against a re-fetched raw file).
There is no reviewer PII in the source (no names/IDs); example text
is CC0 review content, capped as above.

### 2.4 Honesty caveats (README, insights, methods, dashboard, notebook)

- One anonymised women's-clothing retailer, one undated snapshot
  (uploaded 2018; review dates absent), self-selected reviewers with
  a strong positivity skew. Themes describe **these reviews** — not
  the clothing market, not current products, not non-reviewing
  customers. Nothing estimates return rates, sales impact, or churn.
- Licence chain: CC0 as granted by the Kaggle uploader over
  anonymised data ("Anonymous but real source"); cite voluntarily:
  Women's E-Commerce Clothing Reviews (Kaggle, `nicapotato`, v1,
  2018), CC0: Public Domain,
  https://www.kaggle.com/datasets/nicapotato/womens-ecommerce-clothing-reviews
  — and state that the AWS S3 mirror was the download route if it was
  used, with mirror byte-identity to Kaggle v1 unverified beyond the
  row/schema assertions and pinned hash.
- Lexicon sentiment is a transparent baseline with a known ceiling
  (~0.62 accuracy on Day 5); if its accuracy lands below the majority
  baseline here, docs say so plainly — that is a finding about
  accuracy under skew, not a bug to tune away. No lexicon tuning
  against the rating labels after first validation (§4.2).
- Themes are TF-IDF/KMeans constructs: clothing reviews discuss fit,
  fabric, and style in the same breath, so clusters overlap; the
  silhouette score is reported as measured, never re-seeded or
  re-k'd until it looks nice. Theme labels are interpretive names
  justified from top terms + examples, not discovered truths.
- `Age` self-reported; `Intimates` is a normalisation of the
  source's `Initmates`; thin cells (n < 100) are flagged and never
  headline a finding.

## 3. File tree (exact, mirroring Day 53)

58 files in the delivered tree, of which 57 are committed (the raw
CSV is gitignored, §2.3). Nothing else; coder must not add a file
without a plan change.

```
day-54-ai-product-review-insights/
├── README.md requirements.txt pyproject.toml LICENSE
├── .gitignore .pre-commit-config.yaml
├── research_brief.md plan.md test_report.md publisher_handoff.md
├── checkpoint-stage1-researcher.md … checkpoint-stage5-optimizer.md
├── data/README.md data/data_source.json
│   ├── raw/womens_clothing_reviews.csv       (gitignored, §2.3)
│   └── processed/*.csv (15 tables, §6)
├── docs/methods_and_caveats.md
├── notebooks/analysis.ipynb
├── outputs/insights_summary.md outputs/charts/01..05_*.png
├── screenshots/dashboard.png
├── src/__init__.py text_features.py themes.py metrics.py
│       data_pipeline.py make_charts.py app.py requirements.txt
└── tests/conftest.py test_text_features.py test_themes.py
          test_metrics.py test_pipeline.py test_offline.py
          test_make_charts.py test_smoke.py
```

Per-file responsibilities:
- `README.md` — problem, roadmap-deviation note (difference 1),
  headline findings (verified numbers only; every accuracy beside its
  majority baseline), theme + validation charts, how to run (fetch vs
  offline, raw gitignored + SHA pin), caveats up front, CC0 citation.
- `LICENSE` — MIT for code, as Day 53; data licence CC0 credited in
  README and `data/README.md` (code licence ≠ data licence, say so).
- `requirements.txt` / `src/requirements.txt` — identical pins (§7).
- `pyproject.toml` — Day 53 config verbatim in substance (ruff/black
  line-length 88, pytest testpaths, coverage source `src`, mypy
  strict `disallow_untyped_defs`, run from inside the day folder).
- `.gitignore` — Day 53 list plus exact raw path
  `data/raw/womens_clothing_reviews.csv` and `data/raw/*.zip`; must
  **not** exclude `data/`, `data/raw/*`, or processed CSVs;
  `.venv/`, caches, `.coverage`, `.env`, `*.key`,
  `.streamlit/secrets.toml` ignored.
- `.pre-commit-config.yaml` — copy of Day 53 / scaffold version.
- `research_brief.md`, `plan.md` — stages 1–2, unedited by later roles.
- `checkpoint-stage{1..5}-*.md` — one handoff per role (produced /
  verified numbers / gaps / next step), per AGENTS.md.
- `test_report.md` — tester only: commands, exit codes, one coverage
  figure, smoke gate record, hand-validated metrics (§7), chart
  legibility, theme-label-vs-top-terms coherence check, runtimes.
- `publisher_handoff.md` — publisher only: frozen-tree check, live
  Kaggle licence re-check, push, live-link check.
- `data/README.md` — source, CC0 + provenance-chain caveat, download
  routes + stop-and-report rule, schema, cleaning/exclusion counts,
  `Initmates` mapping, file inventory with sizes, rebuild commands
  (fetch / offline), why raw is gitignored and how the SHA pin works.
- `data/data_source.json` — §2.1/§5 contents (dataset, citation,
  licence, record URL, download URL used + route, download date, raw
  filename/bytes/SHA-256, rows/columns, `synthetic: false`, and a
  `model_meta` block: seed, corpus n, TF-IDF params, k, lexicon
  sizes, rating-band definition). No `*_version` fields.
- `data/raw/womens_clothing_reviews.csv` — exactly this one raw file,
  local only, never staged.
- `data/processed/*.csv` — exactly the 15 tables in §6, nothing else.
- `docs/methods_and_caveats.md` — full method: corpus definition,
  deny-list, tokeniser/stopwords, lexicon construction + negation/
  intensifier rules, validation design + baselines, TF-IDF/KMeans
  params + k rationale + silhouette, term-contrast formula, theme
  audit fields, priority-cell rule, action-findings format,
  limitations, what a production review-mining system would need
  (fresh dated reviews, product/size metadata, returns linkage,
  human-labelled validation sample, drift monitoring).
- `notebooks/analysis.ipynb` — executed end-to-end, 0 errors, ~14
  cells (§6); resolves project root from notebook location
  (`_find_root()`), never cwd alone; reads processed CSVs only (raw
  is not committed), reproduces headline numbers, caveats in prose.
- `outputs/insights_summary.md` — Q1–Q5 answered with numbers tied to
  CSVs; action findings in the locked evidence → action → caveat
  format (§4.4), no causal/revenue claim.
- `outputs/charts/01..05_*.png` — exactly the 5 charts in §6.
- `screenshots/dashboard.png` — real capture of the running Streamlit
  app (tester gate), never a mock/composite unless flagged as such.
- `src/__init__.py` — package marker (docstring only).
- `src/text_features.py` — tokeniser, own-code stopword list,
  original positive/negative lexicon word lists + negator/intensifier/
  diminisher sets, lexicon scorer (score, label, hit counts),
  rating-band helper. The one auditable file for all word lists.
- `src/themes.py` — TF-IDF builder (locked params, §4.3), KMeans
  fitting + deterministic theme relabelling, top-term extraction,
  log-odds term contrast, theme audit aggregation, example selection,
  `THEME_LABELS` dict (difference: labels authored by the coder in a
  two-pass step, §4.3).
- `src/metrics.py` — confusion counts, accuracy, per-class
  precision/recall/F1, macro-F1, balanced accuracy, coverage,
  majority baselines. Pure functions on label arrays with
  deterministic handling of neutral predictions (§4.2).
- `src/data_pipeline.py` — fetch (route order §2.1) / cache / offline
  modes (§5), schema assertions, cleaning, lexicon scoring, theme
  fitting, writes all 15 processed CSVs; byte-identical offline
  rebuild.
- `src/make_charts.py` — the 5 PNGs from processed CSVs only.
- `src/app.py` — Streamlit theme explorer (§6); reads committed
  processed CSVs only; no raw text, no refit, no external calls.
- `tests/conftest.py` — shared fixtures (tiny synthetic review frame
  with known ratings/categories, empty text, duplicate texts incl. a
  conflicting-band group, `Initmates` + missing category; hand-
  computable lexicon cases; never the real data for unit logic).
- `tests/test_text_features.py` — tokeniser (contractions, `n't`
  split, punctuation, case), stopword list contains no negator,
  lexicon lists disjoint, no `recommend*` in lexicon, scorer:
  plain positive/negative, negation flip inside/outside the 3-token
  window, intensifier/diminisher weights, tie → neutral, no-hit →
  neutral, rating-band mapping incl. 3★ = mixed.
- `tests/test_themes.py` — TF-IDF params locked, KMeans determinism
  on fixture (same seed → identical assignments + relabelled theme
  IDs), relabelling order (size desc, top-term tie-break), top-term
  ranking tie-break (weight desc, term asc), log-odds formula on
  hand-computed counts, example selection caps/truncation, every
  fitted theme has a `THEME_LABELS` entry, **leakage deny-list test**
  (TF-IDF input is review text only; `Rating`/`Recommended IND`/
  `Positive Feedback Count`/`Age`/`Clothing ID`/`Title` never enter
  the vectoriser or lexicon features — asserted on the pipeline's
  feature inputs).
- `tests/test_metrics.py` — hand-computed confusion/accuracy/
  per-class/macro-F1/balanced accuracy/coverage/majority baseline on
  known arrays, incl. neutral predictions counting as incorrect and
  as FN (not FP), empty-class edge.
- `tests/test_pipeline.py` — schema assertions raise on row/column/
  value mismatch (fixture bytes), route-fallback logic on mocked
  transport failure (no network), cleaning counts (empty text,
  `Unknown`, `Initmates` mapping), processed outputs written with
  expected columns, example caps enforced.
- `tests/test_offline.py` — fixture determinism always runs (two
  pipeline runs on fixture → byte-identical processed CSVs); full
  offline rebuild from the real raw CSV byte-compared when the raw
  file exists, `skipif` with explicit reason when it does not
  (difference 10). Byte-compared tables contain **no environment
  `*_version` rows, no runtimes, no generated-at timestamps** —
  enforced by schema.
- `tests/test_make_charts.py` — 5 chart files created, non-trivial
  size, charted values match their source CSVs.
- `tests/test_smoke.py` — app imports / data-loading + filter
  functions run headless (full server smoke is the tester gate, §7);
  theme filter returns only rows for the selected category; example
  text lengths within caps.

## 4. Analysis design

### 4.1 Leakage deny-list (locked, tested)

Text features come from `Review Text` **only**. Never features, in
any form: `Rating`, `Recommended IND`, `Positive Feedback Count`
(labels/outcomes — validation targets only), `Title`, `Age`,
`Clothing ID`, Division/Department/Class (grouping variables for
breakdowns only, never vectoriser input), `row_index`. No supervised
model exists to leak into (difference 2); the deny-list still binds
the lexicon (difference 8: no `recommend*`) and TF-IDF inputs, and is
asserted in `test_themes.py`.

### 4.2 Lexicon sentiment and validation (locked)

**Lexicon:** original word lists authored in `text_features.py` —
`POSITIVE_WORDS` and `NEGATIVE_WORDS`, each at least 80 unambiguous
evaluative words (e.g. positive: love, beautiful, flattering,
comfortable, perfect, gorgeous, excellent, pleased; negative: poor,
cheap, uncomfortable, disappointing, ugly, flimsy, terrible,
unflattering — coder keeps only words whose polarity does not depend
on topic nouns). No topic nouns, no
star/rating words, no `recommend*`. Lists are disjoint (tested) and
published in `lexicon_terms.csv`. **No tuning against rating labels:**
the lists are authored from general English evaluative vocabulary
before first validation; after validation runs, words are not added/
removed to raise accuracy. Any post-validation lexicon change voids
the validation claim and must be reported as such.

**Scorer (exact):** tokenise (§4.3 tokeniser). Base weight 1.0 per
lexicon hit. Negators {not, no, never, n't, cannot, can't, don't,
didn't, isn't, wasn't, aren't, won't, wouldn't, couldn't, shouldn't,
hardly, barely} flip the polarity of the next lexicon hit within a
3-token window (consumed on use; a second negator resets the window,
no double-negation toggling — limitation stated). Intensifiers
{very, really, so, extremely, absolutely, truly, incredibly, super}
multiply the next hit within 2 tokens by 1.5; diminishers {slightly,
somewhat, kinda, fairly} multiply by 0.5 (same window/consumption).
Score = Σ signed weights; normalised score = score / Σ |weights|
(0 when no hits). Label: score > 0 → positive, < 0 → negative,
= 0 (no hits or exact tie) → neutral. Hit counts (pos/neg) recorded
per review for coverage analysis.

**Rating bands (locked in advance):** 1–2★ = negative, 3★ = mixed,
4–5★ = positive. 3★ is never forced into either class.

**Primary validation (rating bands):** denominator = text-corpus
reviews rated 1–2 or 4–5. Neutral predictions count as **incorrect**
in headline accuracy; coverage (non-neutral share) and accuracy among
covered reviews are printed beside it, never instead of it.
Per-class precision/recall/F1 for the negative and positive classes
(neutral prediction = FN for the true class, FP for neither),
macro-F1 over the two classes, balanced accuracy, full 2×3 confusion
(true band × predicted label). **Majority baselines beside every
accuracy:** always-positive accuracy (= 4–5★ share of the denominator)
and always-negative accuracy. If lexicon accuracy < always-positive,
docs state it in the headline, with macro-F1/balanced accuracy as the
informative comparison under skew.

**Secondary validation (`Recommended IND`):** same scheme on the full
text corpus (true recommend 1 vs 0; predicted positive = recommend,
negative/neutral handled as above), majority baseline =
always-recommend accuracy. Rating↔recommend agreement itself is
reported (cross-tab in `rating_text_disagreement.csv`).

**3★ mixed analysis:** lexicon-label distribution, mean normalised
score, and % recommended split by lexicon label among 3★ reviews —
reported descriptively; lexicon-neutral is not claimed to equal
mixed feelings.

**Disagreement as a finding:** counted cells — 4–5★ with lexicon
negative, 1–2★ with lexicon positive, 1–2★ yet recommended, 4–5★ yet
not recommended — with shares and capped examples (§6,
`example_reviews.csv` disagreement rows chosen by score extremity:
most negative normalised score among 5★, most positive among 1★,
ties by `row_index` asc, 3 each).

### 4.3 TF-IDF themes (locked: joint KMeans, k = 10)

**Tokeniser (shared by lexicon and TF-IDF):** lowercase, curly
apostrophe → straight, regex tokens `[a-z]+(?:'[a-z]+)?`, then split
`n't` into its own token (don't → do, n't) and strip trailing
`'s/'re/'ve/'ll/'d` suffixes. Numbers/punctuation dropped.
**Stopwords:** own-code list in `text_features.py` (~120 English
function words) plus domain artefacts {retailer, item, product};
negators (not, no, never, n't) are **retained** so bigrams like
"not flattering" survive; intensifiers are stopwords for TF-IDF.
Category nouns (dress, top, …) are kept — `max_df` handles ubiquity;
the full list is in code and counted in docs.

**TF-IDF (exact):** `TfidfVectorizer(tokenizer=tokenise,
token_pattern=None, lowercase=False, stop_words=STOPWORDS,
ngram_range=(1,2), min_df=5, max_df=0.40, max_features=4000,
sublinear_tf=True, norm="l2")` on text-corpus review bodies only.

**Clustering (exact):** `KMeans(n_clusters=10, init="k-means++",
n_init=10, max_iter=300, random_state=42, algorithm="lloyd")` on the
L2-normalised TF-IDF matrix (Euclidean on unit vectors ≈ cosine).
k = 10 is locked a priori (difference 6): large enough to separate
fit/fabric/style/quality/occasion talk, small enough for a theme
explorer a human can audit; it is not chosen by silhouette.
**Diagnostic sweep:** k ∈ {6, 8, 10, 12} fitted with identical
settings (the k = 10 fit **is** the headline fit, reused, not refit);
for each k record inertia, silhouette on a fixed subsample (4,000
reviews, seed 42, cosine distance), min/max cluster share. Reported
in `cluster_selection.csv` with `selected` flag on k = 10 and the
honest overlap caveat; a low silhouette is published as measured.

**Deterministic theme IDs:** after fitting, clusters are relabelled
`theme_id` 1–10 by size desc, ties by alphabetically smallest top
term. **Theme labels:** two-pass — coder runs the pipeline once,
inspects top terms + examples per theme, authors `THEME_LABELS`
(theme_id → short interpretive name) in `themes.py` with per-label
justification in the coder checkpoint, re-runs; pipeline **fails** if
any theme lacks a label. Tester checks each label against its top
terms/examples and reports incoherence as a defect.

**Per-theme audit fields (every theme ships all of these):** top 10
terms by centroid weight (weight desc, term asc tie-break), n and
share of corpus, mean rating, % 4–5★ / % 3★ / % 1–2★, % recommended,
lexicon positive/negative/neutral shares, mean normalised lexicon
score, 3 example reviews (§6 selection: closest to centroid overall,
closest among 4–5★, closest among 1–2★ if any, deduped; cosine
distance asc, `row_index` asc tie-break), Division/Department/Class
split with thin-cell flags (cell n < 100). No theme is described by
its label alone anywhere.

### 4.4 Term contrast, priority cells, action findings (locked)

**Frequent positives/negatives:** document-frequency log-odds
between 4–5★ and 1–2★ text (unigrams after tokenisation/stopwords,
negators retained): for term w, a = positive-band docs containing w,
b = positive docs − a, c = negative-band docs containing w,
d = negative docs − c; `log_odds = log((a+0.5)(d+0.5)/((b+0.5)(c+0.5)))`.
Terms with total document frequency < 100 are excluded. Top 15 per
direction (log-odds desc for positive-associated, asc for
negative-associated; ties by term asc) with a, c, shares per band.
Counts always beside the statistic; no cherry-picked quotes as
evidence.

**Priority cells:** theme × Department cells with n ≥ 100 only.
Concern cells: top 10 by 1–2★ share desc (ties: mean rating asc, n
desc, theme_id, department). Strength cells: top 10 by % recommended
desc (ties: mean rating desc, n desc, theme_id, department). Each
cell carries n, mean rating, % 1–2★, % recommended, lexicon-negative
share. `Trend` and any n < 100 cell can never be a priority cell.

**Action findings format (locked):** each finding in
`insights_summary.md` (and summarised in README) is exactly:
**Evidence** (counted theme × category cell or term contrast, with n
and rates, tied to a processed CSV) → **Suggested action** (owner-
style next step: sizing guidance, fabric/quality check, photo/description
accuracy, protect-and-amplify for strength cells) → **Caveat**
(association in these reviews, not proven cause; snapshot age;
what data would confirm it — e.g. returns reasons, size-purchased,
fresh reviews). At least 3 concern and 2 strength findings, each
traceable to `priority_cells.csv` or `term_contrast.csv`. No causal,
revenue, returns-rate, or churn claim anywhere.

## 5. Determinism, runtime and reproducibility

Seed 42 everywhere (KMeans, silhouette subsample); `n_jobs=1` where
applicable; stable sorts with explicit tie-breaks in every ranking
(term weight desc/term asc; score desc/`row_index` asc) — **never
`argpartition`** or other unstable partial sorts; processed floats
6 dp; row order in every processed CSV fixed by its sort key (§6).

Pipeline modes (exact CLI): default = use cached raw if present and
hash matches the pin, else fetch (§2.1); `--offline`/`--use-cache` =
cache only, clear error and non-zero exit if raw absent, **never
writes `data_source.json`** (source stays the live-fetched record,
not clobbered by offline runs); `--fetch` = force re-download, and if
the new bytes' SHA-256 differs from the pinned hash, stop and report
instead of overwriting the pin. Live fetch writes `data_source.json`
only when the file is absent or the hash/route actually changed.

**Runtime budget: full pipeline (offline, incl. k sweep) + pytest
< 10 minutes** (n ≈ 22.6k text reviews, 4,000-feature TF-IDF, 4
KMeans fits); coder records both runtimes in the checkpoint, tester
in `test_report.md` (runtimes never enter byte-compared tables).
Offline rebuild from the cached raw CSV must be **byte-identical**
across all 15 processed CSVs (hash-verified in `test_offline.py`
where raw exists, and by the tester).

## 6. Processed tables (15, exact), charts (5), notebook, dashboard

Processed CSVs in `data/processed/` — these 15, no more, no fewer.
No `*_version` rows, no runtimes, no timestamps in any of them.
Budget ≤1 MB total (§2.3). Floats 6 dp. Thin-cell flag = n < 100.

1. `data_quality.csv` — `metric,value,expected,note`: rows, columns,
   index-column check, empty-text count, title-only count, missing
   per category field, `Initmates` rows remapped, duplicate-text
   rows/groups/conflicting-band groups, rating/recommend shares,
   Age min/max, Positive Feedback max/median, distinct Clothing IDs,
   category cardinalities, corpus n. Sorted by metric.
2. `rating_distribution.csv` — `rating,band,n,share,
   pct_recommended,mean_lexicon_score` for ratings 1–5 (text corpus;
   band ∈ {negative,mixed,positive}). Sorted by rating.
3. `category_summary.csv` — `category_type,category,n,share,
   mean_rating,pct_4_5,pct_1_2,pct_recommended,mean_lexicon_score,
   pct_lexicon_positive,pct_lexicon_negative,thin_cell_flag`;
   category_type ∈ {division,department,class,age_band} (age bands
   18–29/30–39/40–49/50–59/60+, self-reported, descriptive only;
   `Unknown` rows included where missing). Sorted by category_type,
   category.
4. `sentiment_validation.csv` — `label_source,n,accuracy,coverage,
   accuracy_covered,majority_baseline_accuracy,
   always_negative_accuracy,macro_f1,balanced_accuracy`;
   label_source ∈ {rating_band,recommended}. Sorted by label_source.
5. `sentiment_confusion.csv` — `label_source,true_label,
   predicted_label,n,share_of_true`; predicted ∈
   {positive,negative,neutral}; 2×3 per label source. Sorted by
   label_source, true_label, predicted_label.
6. `sentiment_per_class.csv` — `label_source,class,precision,recall,
   f1,support`. Sorted by label_source, class.
7. `rating_text_disagreement.csv` — `rating_band,lexicon_label,
   recommended,n,share_of_corpus,mean_normalised_score` (full
   cross-tab incl. 3★ mixed) plus the four §4.2 disagreement cells
   identifiable from it. Sorted by rating_band, lexicon_label,
   recommended.
8. `lexicon_terms.csv` — `term,polarity_or_role,weight`; every
   positive/negative lexicon word (weight 1.0), negators,
   intensifiers (1.5), diminishers (0.5). Sorted by
   polarity_or_role, term.
9. `term_contrast.csv` — `direction,rank,term,log_odds,
   docs_positive_band,docs_negative_band,share_positive_band,
   share_negative_band`; direction ∈ {positive_associated,
   negative_associated}, 15 each (§4.4). Sorted by direction, rank.
10. `cluster_selection.csv` — `k,inertia,silhouette_subsample,
    silhouette_n,min_cluster_share,max_cluster_share,selected`;
    k ∈ {6,8,10,12}, selected only on k = 10. Sorted by k.
11. `theme_summary.csv` — `theme_id,theme_label,n,share,mean_rating,
    pct_4_5,pct_3,pct_1_2,pct_recommended,pct_lexicon_positive,
    pct_lexicon_negative,pct_lexicon_neutral,
    mean_normalised_score,top_terms` (top_terms = top 5 terms,
    `;`-joined, matching `theme_terms.csv` ranks 1–5). Sorted by
    theme_id.
12. `theme_terms.csv` — `theme_id,rank,term,centroid_weight`; top 10
    per theme. Sorted by theme_id, rank.
13. `theme_by_category.csv` — `theme_id,category_type,category,n,
    share_within_category,share_within_theme,mean_rating,
    pct_recommended,pct_1_2,thin_cell_flag`; category_type ∈
    {division,department,class}. Sorted by theme_id, category_type,
    category.
14. `priority_cells.csv` — `direction,rank,theme_id,theme_label,
    department,n,mean_rating,pct_1_2,pct_recommended,
    pct_lexicon_negative`; direction ∈ {concern,strength}, 10 each
    (§4.4). Sorted by direction, rank.
15. `example_reviews.csv` — `selection_reason,theme_id,row_index,
    rating,recommended,department,class,lexicon_label,
    normalised_score,title_truncated,review_text_truncated,
    text_truncated_flag`; selection_reason ∈ {theme_typical,
    theme_positive_example,theme_negative_example,
    disagreement_high_rating_negative_text,
    disagreement_low_rating_positive_text}; ≤36 rows (10 themes × 3
    + 6 disagreement), text ≤240 chars, title ≤80, no Age/Clothing
    ID (§2.3). Sorted by selection_reason, theme_id, row_index.
Coder must not add a 16th processed table without a plan change.
Theme labels + TF-IDF/KMeans params + lexicon sizes also recorded in
the `model_meta` block of `data/data_source.json` (JSON, not a
byte-compared CSV; still no versions/timestamps beyond download
date).

Charts in `outputs/charts/` — exactly 5 PNGs, legible at README
width, bars from zero, counts labelled, caveat in subtitle where a
chart could be misread. Each chart's data source is a processed CSV
(make_charts reads nothing else):
1. `01_rating_distribution.png` — bars for ratings 1–5 (n + share
   labelled), % recommended annotated per bar; source
   `rating_distribution.csv`; subtitle "positivity skew: majority
   baseline beside every accuracy figure".
2. `02_sentiment_validation.png` — confusion heatmap (true rating
   band × lexicon label, counts + row %) with accuracy vs
   always-positive baseline annotated; source
   `sentiment_confusion.csv` + `sentiment_validation.csv`; subtitle
   "neutral predictions count as incorrect; 3★ mixed excluded from
   this denominator".
3. `03_theme_landscape.png` — horizontal bars per theme (n, sorted
   n desc, theme_id labelled on each bar), bar colour by mean rating
   with colour scale, %
   recommended + top terms labelled; source `theme_summary.csv`;
   subtitle "themes are TF-IDF/KMeans constructs; clusters overlap".
4. `04_term_contrast.png` — diverging horizontal bars, top
   positive-associated vs negative-associated terms by log-odds,
   document counts annotated; source `term_contrast.csv`; subtitle
   "document-frequency log-odds, 4–5★ vs 1–2★ text, min df 100".
5. `05_department_theme_heatmap.png` — Department × theme heatmap of
   share within department, cell % labelled, `Trend` row flagged
   thin; source `theme_by_category.csv` (department rows); subtitle
   "share of each department's text reviews; thin cells flagged".

Notebook `notebooks/analysis.ipynb` (~14 cells, executed, 0 errors):
1 md title/problem/deviation note; 2 code `_find_root()` + load
processed CSVs; 3 md data/corpus/exclusions; 4 code data_quality +
rating distribution (skew, baselines); 5 code sentiment validation
vs baselines (Q1); 6 code confusion + per-class + disagreement;
7 md lexicon method + no-tuning rule; 8 code term contrast (Q3);
9 md TF-IDF/KMeans design + k rationale; 10 code cluster selection +
silhouette honesty; 11 code theme summary audit table (Q2);
12 code theme × department + priority cells (Q4); 13 code example
reviews for two themes; 14 md action findings summary + caveats
(Q5). No refitting in the notebook — it reads committed tables and
reproduces headline numbers.

Dashboard (`src/app.py`, Streamlit, reads committed processed CSVs
only — raw text is not in the repo):
- Header KPI row: reviews 23,486, text-corpus n, % 4–5★, %
  recommended, lexicon accuracy vs always-positive baseline (both
  numbers, never accuracy alone), themes k = 10 with silhouette;
  "one anonymised retailer, Kaggle CC0 snapshot uploaded 2018, no
  review dates" in header.
- Tab 1 "Theme explorer": filters — category type
  (Division/Department/Class) + category value (from
  `theme_by_category.csv`, `Unknown`/thin cells shown flagged), and
  theme selector. Selecting a category re-ranks themes by share
  within that category with n/mean rating/% recommended; selecting a
  theme shows label, top 10 terms, audit stats, category split, and
  its 3 example reviews. Filter scope stated on-tab: filters use
  precomputed tables only, so category and rating-band cannot be
  cross-filtered beyond what the tables carry — no fake
  cross-filtering.
- Tab 2 "Sentiment validation": validation + confusion + per-class
  tables, chart 02, disagreement counts, lexicon sizes + link to
  `lexicon_terms.csv`, no-tuning rule in text.
- Tab 3 "Categories & priority cells": category summary table
  (thin flags), chart 05, priority concern/strength cells.
- Tab 4 "Action findings": priority-cell evidence table with the
  evidence → action → caveat format explained and a pointer to
  `outputs/insights_summary.md` for the authored findings (app does
  not duplicate action text that could drift from the doc).
- Tab 5 "Methods & caveats": provenance + CC0 chain, roadmap
  deviation, corpus/exclusions, deny-list, lexicon + clustering
  params, limitations, production needs.
No live scoring of user-pasted text (the lexicon could do it, but it
invites production-sentiment readings this day explicitly disclaims);
no refit, no pickle, no external calls in the app.

## 7. Dependencies and quality gates

Day 53 pins verbatim (Python 3.12.3). `requests` kept for pin
consistency although fetch is stdlib (difference 9). No new runtime
dependency.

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
```

Gates (coder before handoff; tester re-runs; CI enforces):
- venv exists with pinned deps installed; coder hands off a working
  venv. Pipeline (offline) + pytest runtime < 10 min (§5), recorded.
- `black --check` + `ruff check` clean; `mypy src tests` clean, run
  from inside the day folder (strict-by-default, typed tests included).
- `pytest` passes with coverage at/above the CI threshold
  (`--cov=src --cov-fail-under=30`, the Day 53 floor); **one**
  coverage figure recorded in `test_report.md` (app.py exercised by
  smoke, not pytest — expected, stated openly).
- Notebook executed, 0 errors; offline rebuild byte-identical where
  raw exists (§5); no version/runtime/timestamp rows in byte-compared
  tables; raw CSV unstaged and gitignored (verify with
  `git status`/`git check-ignore`).
- Orchestrator validate 11/11 — requires the day-54 named-file
  data-size exemption for `data/raw/womens_clothing_reviews.csv` in
  `agents/orchestrator.py` (difference 4; coder adds it, mirroring
  the Day 31/32 entries with a dated comment: gitignored local cache,
  never committed, validator walks `data/` without honouring
  `.gitignore`). No other orchestrator change.
- Streamlit smoke (tester, mandatory): fresh port ≥8502 (never 8501),
  HTTP 200 on `/` and `/_stcore/health`, clean log, real full-page
  screenshot to `screenshots/dashboard.png` (<1 MB), server killed,
  port verified free; port/statuses/screenshot size recorded.
- **Hand-validation targets (exact)**: tester independently
  recomputes, without importing `src/`: (a) from
  `sentiment_confusion.csv` (rating_band rows) the headline accuracy
  and always-positive baseline, matching `sentiment_validation.csv`
  to 6 dp; (b) theme shares in `theme_summary.csv` sum to 1 and the
  n-weighted mean rating matches the corpus mean rating implied by
  `rating_distribution.csv` (6 dp, allowing only stated rounding);
  (c) manual lexicon scoring of 3 `example_reviews.csv` rows against
  `lexicon_terms.csv` (applying negation/intensifier rules by hand),
  matching the recorded labels. All 5 charts legibility-checked;
  every published number verified against committed CSVs; every theme
  label checked against its top terms/examples.
- Publisher frozen-tree check immediately before push: every file the
  READMEs reference exists on disk; raw CSV absent from the staged
  set; **live Kaggle licence line re-checked** (CC0 provenance chain,
  §2.4) — if changed, stop and escalate; live GitHub page renders.
- Root updates (publisher/optimizer, spec): root `README.md` day-54
  table row mirroring the Day 53 row format — dataset + CC0 +
  roadmap-deviation note (Online Retail has no review text), corpus
  n, lexicon accuracy vs majority baseline + macro-F1, k = 10 themes
  + silhouette, top concern/strength cells, caveats, pytest count +
  single coverage figure, status Done with date — plus the Day 54
  headline-findings paragraph and insights link in the Day 53
  positions. Root `CHANGELOG.md`: new dated
  `## YYYY-MM-DD — Day 54: AI Product Review Insights` entry at the
  top of the dated entries, mirroring Day 53's entry structure
  (source/route/hash/raw-gitignored, deviation rationale, protocol,
  locked TF-IDF/KMeans/lexicon params, headline metrics vs baselines,
  caveats, test counts). Dependabot config already covers every
  day's `requirements.txt` (verify day-54 entry exists or is
  glob-covered, add if the config enumerates days explicitly).

## 8. Success checklist (gate)

- [ ] Roadmap deviation (Women's E-Commerce Clothing Reviews, Kaggle
      CC0, not Online Retail, not UCI) recorded with reason in
      plan/README/methods/app; no recommender/churn claim anywhere
- [ ] Download route order followed (S3 → Kaggle endpoint only on
      transport failure); stop-and-report triggers honoured; no UCI
      911 switch, no third-party mirror, no synthetic text, no Kaggle
      credentials created
- [ ] Raw CSV gitignored by exact path, unstaged, SHA-256 + bytes +
      route/URL pinned in `data_source.json`; committed data
      <1 MB/file and <5 MB total (target ≤1 MB); orchestrator day-54
      exemption added; validate 11/11
- [ ] Schema asserted: 23,486 rows, 10 named columns (+ index column
      handled), Rating/Recommended value sets; exclusions counted
      (empty text, title-only, missing category → `Unknown`,
      `Initmates` → `Intimates`); duplicates counted, never deduped
- [ ] Deny-list honoured and tested: text features from Review Text
      only; Rating/Recommended/Positive Feedback/Title/Age/Clothing
      ID/categories never features; no `recommend*` in lexicon
- [ ] Lexicon original, ≥80 words per polarity, disjoint, published
      in `lexicon_terms.csv`; negation/intensifier/diminisher rules
      as §4.2; no tuning against rating labels after validation
- [ ] Rating bands locked (1–2 negative, 3 mixed separate, 4–5
      positive); validation vs rating bands and Recommended IND with
      accuracy + coverage + covered accuracy, 2×3 confusion,
      per-class P/R/F1, macro-F1, balanced accuracy, and majority
      baselines beside every accuracy; below-baseline result stated
      plainly if that is what the data gives
- [ ] Disagreement cells counted with shares + capped examples; 3★
      mixed analysed separately, never forced into a class
- [ ] TF-IDF params exact (§4.3); joint KMeans k = 10 locked a
      priori, seed 42, n_init 10; k sweep {6,8,10,12} diagnostic
      only with silhouette subsample reported honestly
- [ ] Every theme auditable: top 10 terms, n/share, mean rating,
      band + lexicon shares, % recommended, 3 examples, category
      split with thin-cell flags; theme IDs deterministic; labels
      justified in coder checkpoint and coherence-checked by tester
- [ ] Term contrast log-odds with counts, min df 100, top 15 per
      direction, stable tie-breaks; priority cells n ≥ 100 only,
      concern + strength, locked selection rules
- [ ] Action findings ≥3 concern + ≥2 strength in evidence → action
      → caveat format, each tied to a counted cell; no causal/
      revenue/returns/churn claim anywhere
- [ ] Example reviews ≤36 rows, text ≤240 chars, title ≤80,
      truncation flagged, no Age/Clothing ID; full corpus never
      committed
- [ ] Exactly 15 processed CSVs and 5 charts as specified (§6),
      charts legible/to scale with caveat subtitles and named CSV
      sources; notebook ~14 cells executed, 0 errors, processed
      CSVs only
- [ ] Determinism: seed 42, stable sorts + explicit tie-breaks,
      never `argpartition`; offline rebuild byte-identical where raw
      exists; `data_source.json` not clobbered offline; no
      version/runtime/timestamp rows in byte-compared tables
- [ ] black/ruff/mypy clean from inside day folder; pytest passes,
      one coverage figure recorded (≥30 floor); pipeline + pytest
      < 10 min, runtimes in reports only
- [ ] Streamlit smoke ≥8502, HTTP 200 + health, real screenshot
      <1 MB, server killed, port free; theme-explorer filter scope
      stated on-tab, no fake cross-filtering, no live text scoring
- [ ] Hand-validated accuracy + baseline, theme-share/weighted-mean
      identity, and 3 manual lexicon scorings exact (§7)
- [ ] README/insights/methods/dashboard carry snapshot/skew/lexicon-
      ceiling/theme-overlap caveats prominently; CC0 citation +
      provenance-chain + mirror caveats; every number verified
      against committed CSVs
- [ ] Root README row + findings paragraph and CHANGELOG entry per
      §7 spec; live Kaggle licence re-checked (publisher)
- [ ] Frozen-tree check; staged files md5-identical to disk, raw CSV
      absent from staged set (publisher)

## 9. Risks

The headline risk is a meaningless accuracy: with ~77.5% of ratings
at 4–5★ and ~82% recommending, always-positive beats most honest
lexicons, so accuracy without its majority baseline would mislead in
whichever direction flatters the author — the locked reporting
(baselines beside every accuracy, macro-F1/balanced accuracy,
coverage, no post-validation lexicon tuning) keeps the ceiling
visible, and a below-baseline accuracy is the finding, not a failure
to hide. Themes may disappoint: TF-IDF/KMeans on short clothing
reviews often yields product-type clusters (dresses vs tops) rather
than attribute themes (fit vs fabric), and overlap will keep the
silhouette low — the audit fields, term contrast, and priority cells
carry the actionable content even if some themes are product-shaped,
and labels must say what the top terms actually show, not what was
hoped. The provenance chain is the weakest in the portfolio so far:
CC0 granted by an uploader over anonymised data from an unnamed
retailer, downloaded via an AWS mirror whose byte-identity to Kaggle
v1 cannot be proven — mitigated by row/schema assertions, the pinned
SHA-256, recorded route, disclosed caveat, and the publisher's live
licence re-check, with stop-and-report if anything diverges. The raw
file's absence from the repo means CI cannot rebuild processed tables
from source (offline byte-compare is local-only, difference 10) — the
committed aggregates, example caps, and hand-validation identities
are the public audit trail, and a reader who re-fetches can verify
the hash. Finally, the snapshot is undated and pre-2018-upload:
products, sizing, and quality may have changed entirely, so every
action finding is framed as "what these reviews say, and what fresh
data would confirm" — never as current merchandising instruction.
