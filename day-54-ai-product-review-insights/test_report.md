# Day 54 — Test report (Stage 4: Tester, 2026-12-31)

Verify only: no code/docs edited, nothing installed/provisioned
(coder's existing `.venv`, Python 3.12.3), no staging/push/browser.
All commands run inside the day folder unless stated. The only file
overwritten besides this report and the Stage 4 checkpoint is
`screenshots/dashboard.png`, replaced with my own real smoke capture.

## Verdict

**CONDITIONAL PASS.** Every headline coder claim reproduced exactly
(lexicon below baseline, themes, priority cell, coverage, offline
byte-identity, smoke, validate 11/11). Three exact-number defects in
the data-quality layer must be fixed before publish (below); they do
not touch any headline finding, theme, or validation metric, but a
committed CSV and three docs currently publish wrong counts. Plan §8
root README/CHANGELOG + publisher frozen-tree/staging remain
optimizer/publisher scope, not coder defects. Coordinator override
noted: `agents/orchestrator.py` was not modified; validate was run on
the committed-tree equivalent (raw moved out, SHA-verified restore).

## Defects (fix required, exact)

1. **Missing-category counts double-counted: 28 published, 14 true.**
   `src/data_pipeline.py:327` computes
   `df[column].isna().sum() + (df[column].fillna("") == "").sum()` —
   the same 14 NaN rows are counted twice (once as NaN, once as
   filled-empty). Independent recount from raw: Division, Department
   and Class each have **14** missing rows raw, 13 in corpus (the
   corpus `Unknown` n=13 in `category_summary.csv` is correct).
   Wrong value 28 appears in `data/processed/data_quality.csv`
   (`missing_division/department/class`), `docs/methods_and_caveats.md:47`,
   `data/README.md:44`, `outputs/insights_summary.md:109`, and the
   executed notebook output. Fix the expression (count missing once,
   e.g. `isna` or stripped-empty, not both), rerun pipeline +
   notebook, update the three docs.
2. **`initmates_rows_remapped` = 0 is wrong for Division.**
   `src/data_pipeline.py:341-342` counts `Initmates` only in
   Department Name (0), but raw **Division Name has 1,502
   `Initmates` rows (1,426 in corpus)**, remapped to `Intimates` in
   processed tables (`category_summary.csv` division Intimates
   n=1,426). Department/Class have 0. So "affected 0 rows in this
   mirror" (`docs/methods_and_caveats.md:49-50`, `data/README.md:46`,
   coder checkpoint) is false as stated. Fix the metric to count the
   field(s) actually remapped (state raw 1,502 / corpus 1,426, or
   per-field), rerun pipeline + notebook, correct docs.
3. **4–5★ corpus share misrounded: 77.08% published, 77.06% true.**
   17,448/22,641 = 0.770637 → **77.06%**. Wrong at `README.md:53`
   and `outputs/insights_summary.md:14`. (All-rows 77.53% and
   recommended 82.24% are correct; dashboard KPI 77.1% is correct
   at 1 dp.)

After fixes 1–2 the pipeline rerun will change
`data/processed/data_quality.csv` (only); re-verify offline
byte-identity and notebook 0 errors on the new tree before publish.

## Gates (exit codes, exact)

- `.venv/bin/python -m py_compile src/*.py tests/*.py` — OK (exit 0).
- `.venv/bin/black --check src tests` — exit 0, 15 files unchanged.
- `.venv/bin/ruff check src tests` — exit 0, all checks passed.
- `.venv/bin/python -m mypy src tests` (inside day folder) — exit 0,
  "Success: no issues found in 15 source files" (~3.4 s wall).
- `.venv/bin/python -m pytest --cov=src --cov-fail-under=30 -q` —
  exit 0, **33 passed in 51.04 s** (wall 56.7 s).
  **Coverage (one figure): 82.66%** (888 stmts, 154 miss; app.py
  26.98%, exercised by the smoke gate below, not pytest — expected;
  text_features/themes 100%). Matches the coder claim exactly.
- Orchestrator validate (portfolio root,
  `python3 agents/orchestrator.py --day 54 validate`) on the
  committed-tree equivalent: gitignored raw moved to `/tmp`, SHA-256
  `bd93cc51…e36ee0` verified before move and after restore — exit 0,
  **11/11 checks passed** (internal pytest 32 passed, 1 skipped in
  5.58 s — the offline byte-compare skip with raw absent, designed
  fresh-CI behaviour; data/ = 56 KB). No orchestrator modification
  (coordinator override honoured).

## Offline reproducibility

SHA-256 of all 15 processed CSVs + `data/data_source.json` recorded,
then `PYTHONHASHSEED=12345 .venv/bin/python src/data_pipeline.py
--offline` (exit 0, 40.3 s wall, `rows=23486 corpus_n=22641
tables=15 mode=offline`): **all 16 files byte-identical**
(`sha256sum -c` 16/16 OK) under a different hash seed;
`data_source.json` unchanged and still records the live S3 fetch
(`download_route: aws_s3_mirror`, `synthetic: false`, raw 8,483,448 B,
SHA-256 `bd93cc515747ad1f87b8bc863c9e40da758509e6db6506a96d06976e61e36ee0`
— independently re-hashed from disk, exact). Re-checked 16/16 OK
after validate/raw restore; no drift. Pipeline (40.3 s) + pytest
wall (56.7 s) ≈ 1.6 min, inside the <10 min budget. No
`*_version`/runtime/timestamp rows in processed CSVs (`_version`
appears only in a test asserting its absence); `argpartition`
appears only in a docstring saying it is never used.

## Hand validation (plan §7, independent — no `src/` imports)

From `data/processed/sentiment_confusion.csv` arithmetic only:

- Rating band: n = 698+530+1,142+214+920+16,314 = **19,818**;
  correct 698+16,314 = 17,012; accuracy 17,012/19,818 =
  **0.858412**; always-positive 17,448/19,818 = **0.880412**
  (lexicon below baseline, as headlined); always-negative
  2,370/19,818 = 0.119588; coverage 18,368/19,818 = 0.926834;
  covered accuracy 17,012/18,368 = 0.926176. All exact vs
  `sentiment_validation.csv`.
- Per-class: negative TP 698, predicted 912, support 2,370 →
  P 0.765351, **R 0.294515**, F1 0.425350; positive TP 16,314,
  predicted 17,456, support 17,448 → P 0.934578, R 0.935007,
  F1 0.934793. Exact vs `sentiment_per_class.csv`; macro-F1
  (0.425350+0.934793)/2 = 0.680071 ✓.
- Recommended: n = 22,641, correct 994+17,133 = 18,127, accuracy
  **0.800627** vs always-recommend 18,540/22,641 = **0.818868**;
  coverage 0.911886, covered 0.877991. Exact.
- Theme identity: theme n sums to **22,641**; shares sum 1.000002
  (6 dp rounding); n-weighted theme mean rating **4.183561** =
  corpus mean from `rating_distribution.csv` (Σ rating·n / 22,641)
  exactly. T1 n=5,879 mean 3.808811; T10 n=731 mean 4.808482;
  k=10 silhouette 0.010263 (4,000 subsample) — all as claimed.
- Priority cell recount from raw: refit locked TF-IDF/KMeans
  (seed 42) on the 22,641 corpus reproduced theme sizes exactly
  (5,879/3,763/3,273/3,237/1,363/1,363/1,174/1,074/784/731);
  T1×Dresses **n=652, 142 rated 1–2★ = 21.7791%, mean 3.622699,
  64.7239% recommended** — exact vs `priority_cells.csv` and
  `theme_by_category.csv`. All 20 priority cells n≥100 (min 156).

### Three manual lexicon scorings (traced token-by-token, then code)

Rules read from `src/text_features.py` (`score_text`): base ±1;
negator flips next hit within 3 tokens, consumed; intensifier ×1.5 /
diminisher ×0.5 on next hit within 2 tokens; label by sign, tie/no
hits neutral; normalised = score/Σ|signed|.

1. "Very beautiful but not comfortable, slightly cheap" — very
   (intensifier) → beautiful +1.5; not (negator) → comfortable
   flipped −1.0; slightly (diminisher) → cheap −0.5. Score **0.0,
   neutral**, normalised 0.0, pos hits 1 / neg hits 2. Code: exact.
2. "I don't love it, it's really ugly" — don't → do + n't (negator)
   → love flipped −1.0; it's → it; really (intensifier) → ugly
   −1.5. Score **−2.5, negative**, normalised −1.0, neg hits 2.
   Code: exact.
3. "No good, never flattering, somewhat soft" — no → good flipped
   −1.0; never → flattering flipped −1.0; somewhat (diminisher) →
   soft +0.5. Score **−1.5, negative**, normalised −1.5/2.5 = −0.6,
   pos 1 / neg 2. Code: exact.

## Leakage / deny-list audit

Text features from Review Text only (`prepare_corpus` scores
`corpus["text"]`; TF-IDF tokeniser shared, negators retained,
intensifiers stopworded for TF-IDF). Rating/Recommended/Positive
Feedback/Title/Age/Clothing ID/categories never enter lexicon or
TF-IDF; they are validation labels / breakdown keys only. Lexicon
101 positive / 102 negative, disjoint, ≥80 each, **no `recommend*`
term** (grep of `lexicon_terms.csv` empty), negators 17 /
intensifiers 8 / diminishers 4 as published. Rating bands locked
1–2/3/4–5, 3★ never forced into a class (disagreement table keeps
mixed separate, shares sum over corpus). TF-IDF params exact in code
(1–2 grams, min_df 5, max_df 0.40, max_features 4,000, sublinear,
L2); KMeans k=10, seed 42, n_init 10, max_iter 300; sweep
{6,8,10,12} diagnostic, k12 silhouette 0.010638 > k10 honestly
published, k not chosen by silhouette. Term contrast min df 100,
15/direction, counts beside every term (positive product nouns with
0 negative-band docs disclosed in README/chart). Example reviews
36 rows, text ≤240 chars (max exactly 240), title ≤80 (max 50),
truncation flagged, no Age/Clothing ID columns. No
causal/revenue/returns/churn/recommender claim anywhere (grep hits
are all negations in caveats). Action findings 3 concern + 2
strength, evidence → action → caveat, each tied to a counted cell.

## Theme-label coherence (T1–T10 vs top terms + examples + dept mix)

All 10 labels coherent with top-10 terms and the 3 published
examples per theme. Notes, not defects: T1 "Tops: …" is 57.0% Tops
department (16.2% Bottoms, 11.1% Dresses — hence the T1×Dresses
priority cell, correctly not hidden by the label); T4 "Jeans and
pants" is 42.9% Bottoms / 35.6% Tops by department — label follows
terms/examples (great/jeans/love/pants/fit/comfortable), and
insights Strength 2 explicitly discloses text-defined membership
crossing departments. T9 "Can't wait to wear it" matches examples;
the `ca n't` tokenisation artefact is disclosed in
`docs/methods_and_caveats.md:72` and visible in chart 03. T3/T7
sizing problem/praise split and T10 compliments are clean. No
incoherent label found.

## Streamlit smoke (mandatory gate)

Fresh port **8503** (8502 not reused), `.venv/bin/streamlit run
src/app.py --server.port 8503`: HTTP **200** on `/` (7,863 B) and
`/_stcore/health` (`ok`), clean server log (no errors/warnings).
Real screenshot captured with Playwright (Day 53 venv tooling only,
not a project dependency) at 1400×1600, visually checked: caveat
banner front-centre, KPIs 23,486 / 22,641 / 77.1% / 82.2% /
**0.858 / 0.880** / silhouette 0.010, source + CC0 + SHA-pin line,
theme explorer with filter-scope stated on-tab (no fake
cross-filtering, no live scoring), thin cells flagged. Saved as
`screenshots/dashboard.png` (**147,467 B**, <1 MB; replaces coder's
151,779 B). Server killed (PID verified), **port 8503 verified
free** (`ss` no listener, curl fails).

## Charts (all 5 viewed)

Legible, to scale (bars from zero), counts/shares labelled, caveat
subtitles, values match CSVs spot-checked (chart 01 n/share/
recommend per star; chart 02 confusion counts/shares; chart 03
n/mean/%rec/top terms per theme — T6 plotted above T5 at equal
n=1,363, ordering by mean, not an error; chart 04 log-odds with doc
counts, `complaint` positive-associated with 172 vs 2 docs shown,
readable as "no complaints" phrasing, counts prevent misreading;
chart 05 department shares, Unknown thin n=13 / Trend small n=118
labelled). No overlaps or clipped labels found.

## Docs / frozen tree / sizes

README/insights/methods caveats front-centre (snapshot/skew/
below-baseline lexicon ceiling/theme overlap/CC0 + mirror
provenance chain/roadmap deviation) and headline numbers
spot-checked vs CSVs — all match except defects 1–3 above.
Notebook 14 cells (9 code), **0 error outputs**, processed CSVs
only. Exactly 15 processed CSVs + 5 charts. Committed data
(processed + `data_source.json` + `data/README.md`) 56,338 B total,
largest processed file 20,185 B — each <1 MB, total <5 MB. Raw CSV
gitignored by exact path `data/raw/womens_clothing_reviews.csv`
(+ `data/raw/*.zip`, no broad `data/` exclusion); this workspace is
not a git checkout, so staged-set absence is publisher-verified in
the real repo. All README/insight/data-README/methods relative
links resolve to files on disk (LICENSE, data/README,
data_source.json, methods, charts 01+02+03, insights, dashboard
screenshot). `requirements.txt` identical to `src/requirements.txt`,
pinned `==`.

## Next step

Optimizer: fix defects 1–3 at the exact lines above (pipeline
expressions + doc numbers), rerun pipeline offline + notebook,
re-verify data_quality-only diff, pytest + mypy, and the single
coverage figure **82.66%** (re-record if it moves); keep
below-baseline accuracy and all caveats prominent; then root
README row/findings + CHANGELOG per plan §7. Publisher: frozen-tree
+ staged-set raw-absence + live Kaggle licence re-check.
