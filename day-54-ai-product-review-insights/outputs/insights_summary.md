# Day 54 — Insights summary: AI Product Review Insights

> **Caveats first.** One anonymised women's-clothing retailer, one
> undated Kaggle snapshot uploaded 2018 (CC0: Public Domain as granted
> by the uploader over anonymised data, "Anonymous but real source"),
> self-selected reviewers with a strong positivity skew. Themes
> describe **these reviews** — not the clothing market, not current
> products, not non-reviewing customers. Nothing here estimates return
> rates, sales impact or churn, and no finding is causal. Sentiment is
> not product quality. Not production.

Corpus: 23,486 reviews, of which 22,641 have non-empty review text
(845 empty, 1 of them title-only, excluded from text analysis only).
4–5★ is 77.06% of the text corpus (17,448/22,641) and 82.24% of all
rows are marked recommended. Every accuracy below sits beside its
majority baseline.

## Q1 — How well does the lexicon agree with ratings and recommend flags?

**Below the majority baseline on accuracy — stated plainly.** Against
rating bands (1–2★ negative, 4–5★ positive, 3★ mixed separate;
n=19,818), lexicon accuracy is **0.858** vs **0.880** for
always-positive. Against `Recommended IND` (n=22,641), accuracy is
**0.801** vs **0.819** for always-recommend. Under this skew accuracy
mostly measures guessing "positive"; the informative figures are
macro-F1 (0.680 rating-band, 0.636 recommended), balanced accuracy
(0.615 / 0.583) and coverage (0.927 / 0.912 non-neutral, with covered
accuracy 0.926 / 0.878 — neutral predictions count as incorrect in the
headline figures, never hidden). The lexicon (101 positive + 102
negative words, authored before validation, never tuned against the
labels, no `recommend*` word) finds positive text well (positive
recall 0.935) but misses most negative text: negative recall is only
0.295, because 48.2% of 1–2★ reviews (1,142/2,370) read lexicon-
positive — reviewers often praise fabric or style and still rate low
for fit or sizing, which a word list cannot weigh. Negative precision
is 0.765, so when the lexicon does say negative it is usually right;
it just rarely says it. (`sentiment_validation.csv`,
`sentiment_confusion.csv`, `sentiment_per_class.csv`.)

Disagreement is a finding, not noise: 214 reviews are 4–5★ with
lexicon-negative text, 1,142 are 1–2★ with lexicon-positive text, 109
are 1–2★ yet recommended, and 187 are 4–5★ yet not recommended.
3★ mixed reviews (n=2,823) split 66.9% lexicon-positive / 19.3%
neutral / 13.7% negative, and % recommended rises with lexicon label
(24.2% negative, 35.8% neutral, 46.6% positive) — descriptive only;
lexicon-neutral is not claimed to equal mixed feelings.
(`rating_text_disagreement.csv`, capped examples in
`example_reviews.csv`.)

## Q2 — What ten themes organise the text?

Joint TF-IDF (1–2 grams, min_df 5, max_df 0.40, 4,000 features) +
KMeans k=10 (locked a priori, seed 42) over all 22,641 text reviews.
The silhouette is **0.010** on a 4,000-review subsample — very low,
published as measured: clusters overlap heavily, and several themes
are product-shaped rather than attribute-shaped. Labels are
interpretive names justified by top terms + examples
(`theme_summary.csv`, `theme_terms.csv`):

| Theme | n | Share | Mean rating | % recommended | % 1–2★ |
|---|---:|---:|---:|---:|---:|
| T1 Tops: fabric and look, mixed-to-negative | 5,879 | 26.0% | 3.81 | 70.6% | 17.1% |
| T2 Dresses: love, fit and fabric | 3,763 | 16.6% | 4.09 | 78.6% | 11.9% |
| T3 Sizing and ordering (runs small/large) | 3,273 | 14.5% | 4.11 | 82.6% | 9.6% |
| T4 Jeans and pants: great fit and comfort | 3,237 | 14.3% | 4.66 | 95.3% | 3.0% |
| T5 T-shirts and casual shirts | 1,363 | 6.0% | 3.96 | 75.4% | 15.7% |
| T6 Sweaters: softness and colour | 1,363 | 6.0% | 4.15 | 80.0% | 11.6% |
| T7 True-to-size fit praise | 1,174 | 5.2% | 4.56 | 92.8% | 3.6% |
| T8 Versatility: dressed up or down | 1,074 | 4.7% | 4.76 | 98.7% | 1.0% |
| T9 Can't wait to wear it | 784 | 3.5% | 4.33 | 84.1% | 9.4% |
| T10 Compliments received | 731 | 3.2% | 4.81 | 98.2% | 0.8% |

T1 is the concern centre: the largest theme, the lowest mean rating
(3.81) and the highest 1–2★ share (17.1%), with negation-heavy top
terms (top; not; like; n't; fabric). T10/T8/T4 are strength themes
(compliments, versatility, jeans fit/comfort). T3+T7 together (19.6%
of corpus) are sizing talk — split by outcome, problem vs praise.
The k sweep {6, 8, 10, 12} is diagnostic only (silhouette
0.008/0.009/0.010/0.011); k was not chosen by silhouette.
(`cluster_selection.csv`.)

## Q3 — Which terms distinguish 4–5★ from 1–2★ text?

Document-frequency log-odds, min df 100, counts beside every term
(`term_contrast.csv`). Negative-associated terms are evaluative and
actionable: `cheap` (−2.81; 155 negative-band docs vs 73 positive),
`unflattering` (−2.71; 145 vs 75), `disappointed` (−2.50; 251 vs
168), `huge` (−2.06; 191 vs 192 — same count, far higher share of the
small negative band), `returning`/`returned`, `sadly`,
`unfortunately`, `sack`, `tent`, `awkward`. Positive-associated terms
are partly product nouns with zero negative-band documents
(`booties` 236 vs 0, `subtle` 188 vs 0, `cooler`, `keeper`, `flats`,
`sandals`, `heels`) — a small-band artefact to read with the counts,
not as quality signals — plus genuine praise vocabulary
(`compliments` 959 vs 9, `versatile` 534 vs 6, `highly`, `pleased`).
Note `excited` is negative-associated (−1.81): "was so excited, but…"
is a disappointment frame a lexicon cannot parse.

## Q4 — Categories and thin cells

Tops dominate the corpus (10,048; 44.4%), then Dresses (6,145) and
Bottoms (3,662). Department mean ratings are close (Tops 4.16,
Dresses 4.14, Bottoms 4.28, Intimate 4.27, Jackets 4.25) except Trend
(3.84, n=118 — small, and its theme cells are thin) and Unknown
(n=13, thin, never headlined). Theme mix differs sharply by
department: Dresses reviews are 57% T2, Bottoms 38% T4, Tops spread
across T1 (33%), T3 (15%), T5/T6 (12% each). Age bands (self-reported,
descriptive only) differ little: mean rating 4.14–4.29, % recommended
80.9–85.1%, rising slightly with age band. Missing category is 14 rows
per field in the raw file (13 in the text corpus), shown as `Unknown`,
never dropped. (`category_summary.csv`, `theme_by_category.csv`.)

## Q5 — Action findings (evidence → suggested action → caveat)

Priority cells are theme × department with n≥100 only
(`priority_cells.csv`). No causal, revenue, returns-rate or churn
claim is made anywhere below.

### Concern 1 — T1 fabric/look talk in Dresses and Jackets
- **Evidence:** T1×Dresses n=652, 21.8% rated 1–2★, mean 3.62, 64.7%
  recommended — the worst priority cell; T1×Jackets n=331, 20.8%
  1–2★, mean 3.77. T1 top terms are negation-heavy (not; n't; fabric).
- **Suggested action:** quality/merchandising review of fabric
  description and photo accuracy for dress and jacket lines whose
  reviews land in T1 — check whether stated fabric, drape and colour
  match what reviewers describe.
- **Caveat:** association in undated reviews of an unnamed retailer,
  not proven cause; confirm with fresh dated reviews, product-level
  identifiers and returns reasons before changing any listing.

### Concern 2 — T-shirts (T5) in Tops
- **Evidence:** T5×Tops n=1,234, 16.9% 1–2★, mean 3.92, 74.4%
  recommended; negative-associated terms `cheap`, `flimsy`-adjacent
  vocabulary and `huge`/`tent`/`sack` point at fabric weight and
  oversized cut.
- **Suggested action:** check tee fabric-weight/opacity descriptions
  and size-chart guidance (length, relaxed vs regular fit) against
  the complaints; sample-check current equivalents for sheerness.
- **Caveat:** the snapshot predates 2018 upload; current tees may
  differ entirely. Treat as a hypothesis for a fresh review pull,
  not a finding about today's range.

### Concern 3 — Sizing talk (T3) in Bottoms and Jackets
- **Evidence:** T3 is 14.5% of the corpus; T3×Bottoms n=547, 12.4%
  1–2★; T3×Jackets n=237, 11.4% 1–2★. Top terms: small; size;
  medium; large; ordered; runs. The mirror theme T7 (true-to-size
  praise, 92.8% recommended) shows sizing guidance working when it
  is accurate.
- **Suggested action:** audit size charts and "runs small/large"
  flags for bottoms and jackets first; where reviews consistently
  say runs-small, say so on the product page.
- **Caveat:** no size-purchased or returns data exists here, so the
  direction/magnitude per product cannot be estimated from reviews
  alone; link returns-reason data to confirm.

### Strength 1 — Compliments and versatility (T10/T8)
- **Evidence:** T10×Dresses n=255, 99.2% recommended, mean 4.85;
  T8 cells reach 98.4–99.0% recommended (Bottoms n=201, Tops n=452,
  Dresses n=307). `compliments` (959 positive-band docs vs 9) and
  `versatile` (534 vs 6) are among the strongest positive terms.
- **Suggested action:** protect-and-amplify — surface
  wear-it-multiple-ways styling content and compliment-driving
  design details (neckline, drape, colour) in merchandising copy
  for comparable lines.
- **Caveat:** compliment language is a reviewer behaviour, not proof
  a design feature causes satisfaction; validate on fresh reviews
  before crediting specific attributes.

### Strength 2 — Jeans/pants fit and comfort (T4)
- **Evidence:** T4 is 14.3% of corpus at mean 4.66, 95.3%
  recommended; T4×Tops n=1,151 at 99.0% recommended and T4×Jackets
  n=172 at 98.3% (theme assignment crosses departments because the
  text, not the category, defines the theme).
- **Suggested action:** keep fit/comfort language and fit-model
  information prominent for denim/bottoms; use T7 true-to-size
  phrasing as the template for size guidance elsewhere.
- **Caveat:** theme membership is text-derived, so T4 cells outside
  Bottoms are reviews talking like jeans reviews, not jeans sales;
  no revenue or repeat-purchase claim follows.

## What would confirm or refute this

Fresh dated reviews with product/size metadata, returns reasons
linked at order level, and a human-labelled validation sample for
sentiment. Until then: trust the lexicon as a high-precision
negative flag (precision 0.765) rather than an accuracy headline,
read themes as overlapping descriptive constructs (silhouette
0.010), and treat every action above as a prioritised hypothesis.
