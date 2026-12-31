# Checkpoint — Stage 3 Coder (Day 54, 2026-12-31)

## Coordinator override applied

`agents/orchestrator.py` was **not** modified for a validator
data-size exemption (staging stays day-folder + root README/CHANGELOG
only). Instead the validator was run 11/11 on the committed-tree
equivalent: gitignored raw temporarily moved out, validator run,
raw restored with SHA-256 verified identical before/after
(`bd93cc51…e36ee0`). With raw absent the offline byte-compare test
skips with its recorded reason (32 passed, 1 skipped in validator
run) — the designed fresh-CI behaviour. All other plan locks stand.

## Produced (54 files in tree; 53 committed-equivalent + gitignored raw)

Root: `README.md`, `requirements.txt`, `pyproject.toml`, `LICENSE`,
`.gitignore` (exact raw path + `data/raw/*.zip`, no broad `data/`),
`.pre-commit-config.yaml`. Data: `data/README.md`,
`data/data_source.json`, gitignored `data/raw/womens_clothing_reviews.csv`,
15 processed CSVs in `data/processed/` (about 51 KB total, each
<1 MB). Docs/outputs: `docs/methods_and_caveats.md`,
`outputs/insights_summary.md`, 5 charts in `outputs/charts/`,
`notebooks/analysis.ipynb` (14 cells, executed, 0 errors),
`screenshots/dashboard.png` (real Streamlit capture, 151,779 B).
Code: `src/__init__.py`, `text_features.py`, `themes.py`,
`metrics.py`, `data_pipeline.py`, `make_charts.py`, `app.py`,
`src/requirements.txt` (Day 53 pins verbatim, identical copies).
Tests: `tests/conftest.py` + 7 test files. `.venv` exists in the day
folder with pinned deps plus ruff/black/mypy. Remaining planned
files are later stages': `test_report.md`, `publisher_handoff.md`,
`checkpoint-stage4-tester.md`, `checkpoint-stage5-optimizer.md`.

## Verified numbers (exact, from processed CSVs)

- Download: S3 route, first attempt, 2026-12-31. Raw 8,483,448 B,
  SHA-256 `bd93cc515747ad1f87b8bc863c9e40da758509e6db6506a96d06976e61e36ee0`,
  `synthetic: false`. Assertions passed: 23,486 rows, 10 named
  columns + 0-based index column, Rating/Recommended value sets,
  Division 3 / Department 6 / Class 20.
- Corpus 22,641 (845 empty text, 1 title-only); title missing 3,810;
  missing category 28/field raw (13 corpus) → `Unknown`;
  `Initmates` remap affected **0 rows** in this mirror; duplicates
  6 groups / 7 rows beyond first / 0 conflicting-band; distinct
  Clothing IDs 1,206; Age 18–99; Positive Feedback 0–122 median 1.
- Lexicon 101 positive / 102 negative (≥80, disjoint, no
  `recommend*`), authored before first validation, not tuned after.
  Rating-band (n=19,818): accuracy **0.858412 vs always-positive
  0.880412** (below baseline, headline), coverage 0.926834, covered
  accuracy 0.926176, macro-F1 0.680071, balanced accuracy 0.614761,
  always-negative 0.119588. Recommended (n=22,641): accuracy
  0.800627 vs always-recommend 0.818868, coverage 0.911886,
  macro-F1 0.636265, balanced accuracy 0.583245. Per-class
  rating-band: negative P 0.765351 / R 0.294515 / F1 0.425350
  (support 2,370); positive P 0.934578 / R 0.935007 / F1 0.934793
  (support 17,448).
- Hand-validation (coder, from `sentiment_confusion.csv` without
  importing src): correct 698+16,314=17,012; 17,012/19,818=
  0.858412; always-positive 17,448/19,818=0.880412 — matches
  `sentiment_validation.csv` to 6 dp. Theme shares sum 1.000002
  (6 dp rounding); n-weighted theme mean rating 4.183561 vs corpus
  mean 4.183561 from `rating_distribution.csv`.
- Themes k=10 (seed 42): T1 n=5,879 mean 3.808811 17.0947% 1–2★;
  T2 3,763 / 4.086633; T3 3,273 / 4.106019; T4 3,237 / 4.656163;
  T5 1,363 / 3.957447; T6 1,363 / 4.153338; T7 1,174 / 4.563884;
  T8 1,074 / 4.762570; T9 784 / 4.331633; T10 731 / 4.808482.
  Silhouette (4,000 subsample, cosine): k6 0.008207, k8 0.008920,
  **k10 0.010263 selected**, k12 0.010638 — very low, published.
- Priority concern #1 T1×Dresses n=652, 21.7791% 1–2★, mean
  3.622699, 64.7239% recommended. Strength #1 T10×Dresses n=255,
  99.2157% recommended, mean 4.847059. Examples 36 rows, text
  ≤240 chars, title ≤80, no Age/Clothing ID.

## Theme label justification (two-pass, top terms → label)

T1 top/not/like/n't/fabric + lowest mean rating → "Tops: fabric and
look, mixed-to-negative". T2 dress/not/love/like/fit → "Dresses:
love, fit and fabric". T3 small/size/medium/large/ordered/runs →
"Sizing and ordering (runs small/large)". T4 great/jeans/love/
pants/fit/comfortable → "Jeans and pants: great fit and comfort".
T5 shirt/t shirt/love shirt → "T-shirts and casual shirts". T6
sweater/soft/color/love sweater → "Sweaters: softness and colour".
T7 true size/fits true/fit → "True-to-size fit praise". T8 can/
dressed/can dressed/worn/wear → "Versatility: dressed up or down".
T9 ca n't/n't wait/wait wear (can't → ca + n't tokenisation
artefact, disclosed in methods) → "Can't wait to wear it". T10
compliments/many compliments/received/wore → "Compliments
received". Tester: coherence-check each label vs top terms/examples.

## Gates run (all pass)

- black --check + ruff clean; mypy clean from inside day folder
  (`python -m mypy src tests`, 15 files).
- pytest **33 passed**, coverage **82.66%** (single figure,
  `--cov=src --cov-fail-under=30`; app.py via smoke). Runtime
  52.92s. Pipeline offline 41.4s. Pipeline + pytest < 10 min.
- Offline rebuild byte-identical: SHA-256 of all 15 processed CSVs
  and `data_source.json` unchanged after `--offline` run (source
  stays the live-fetched record, never clobbered).
- Streamlit smoke port 8502: HTTP 200 on `/` and `/_stcore/health`,
  clean log, real screenshot 151,779 B visually checked (KPI shows
  0.858 / 0.880, caveat banner, theme explorer), server killed,
  port verified free. Screenshot captured with Playwright from the
  Day 53 venv (tooling only, not a project dependency).
- Charts 01–05 visually checked: legible, bars from zero, counts
  labelled, caveat subtitles. Notebook nbconvert 0 errors.
- Orchestrator validate **11/11** on committed-tree equivalent (see
  override above). No `argpartition` anywhere; stable sorts with
  explicit tie-breaks; no `*_version`/runtime/timestamp rows in
  processed tables.

## Plan deviations / interpretations (for tester/optimizer)

1. Coordinator override: no orchestrator exemption (above).
2. `data_source.json`: download record pinned immediately after
   fetch+assert; a later cache-mode run updates only `model_meta`
   (download fields preserved verbatim). `--offline` never writes it.
3. Secondary-source expectations corrected by recount: missing
   category 28/field (not ~14), title-only 1, `Initmates` 0 rows,
   Trend department n=118 (not thin under n<100; chart 05 labels it
   "small", Unknown n=13 is the thin row; priority cells still
   n≥100 only).
4. `lexicon_terms.csv` negator weight −1.0 (sign-flip semantics,
   documented); `mean_lexicon_score` in rating/category tables is
   the mean normalised score (documented in methods).
5. This workspace copy is not a git repo, so `git check-ignore` /
   staged-set checks could not run here; `.gitignore` exact path
   verified by inspection — publisher must verify raw absent from
   the staged set in the real repo.

## Known gaps / defects for tester

- None known broken. Tester must still: re-run pytest+coverage in
  this venv, Streamlit smoke ≥8502 + own screenshot check, hand-
  validate accuracy/baseline + theme identity + 3 manual lexicon
  scorings, chart legibility, theme-label coherence. Watch: T9
  label vs `ca n't` artefact; positive term-contrast product nouns
  with zero negative-band docs (counts beside them); accuracy below
  baseline must stay in every headline.

## Next role first step

Tester: run the mandatory smoke gate and hand-validations above,
then write `test_report.md` with one coverage figure.
