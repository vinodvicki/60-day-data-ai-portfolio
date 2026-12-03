# Coder Handoff — Day 26 Student Dropout Risk Explorer

**Stage:** coder — COMPLETE, 2026-12-03.
**Venv:** `.venv` (Python 3.12.3) with the Day 25 pinned versions (pandas 3.1.1,
numpy 2.5.5, matplotlib 3.11.2, scikit-learn 1.9.1, scipy 1.18.1, streamlit
1.67.0, requests 2.34.2, pytest 9.2.0, pytest-cov 7.1.0, jupyter 1.1.1,
nbformat 5.11.1, ruff 0.17.4, black 26.10.1, mypy 2.4.1).

## What was produced

- `src/data_pipeline.py` — live fetch (one GET of the direct `data.csv`,
  md5-verified, byte-identical raw), 7 frozen processed CSVs + SQLite DB +
  `data_source.json`; `--live | --offline | --use-cache`; synthetic fallback
  (seed 42, never used — live data verified). Offline rebuild is
  byte-identical (including the SQLite DB) and never clobbers
  `data_source.json`.
- `src/stats.py` — Wilson CIs, group rates (n < 30 pool-or-omit), chi-square
  + Cramér's V, age/marital/nationality pooling, risk factors, risk bands.
- `src/classify.py` — logistic regression (`max_iter=1000`) + decision tree
  (`max_depth=3`), enrolment-only (21) vs full (33) variants, stratified
  80/20, seed 42; macro variables excluded from both; three-class confusion.
- `src/fairness.py` — per-group observed/predicted rates + dropout recall,
  demographic-parity and equal-opportunity gaps, full + test scopes.
- `src/sql_queries.py` — the 4 canonical SQL queries + `run_queries()`.
- `src/make_charts.py` — 4 charts (1280 px wide), viewed and fixed for
  legibility (see Defects fixed).
- `src/app.py` — Streamlit dashboard (sidebar filters, KPI row, target /
  signals / fairness / classifier / risk-band panels, ethics panel always
  visible, footer attribution).
- `notebooks/analysis.ipynb` — 21 cells, executes with 0 errors, including
  from a copy without `data/raw/`.
- `tests/` — 8 files (conftest, pipeline, stats, classify, fairness, sql,
  make_charts, smoke), 51 tests.
- `README.md`, `data/README.md`, `outputs/insights_summary.md` — all filled
  in, charts embedded in the README Visuals section.
- `ETHICS_AND_LIMITATIONS.md` — ethics and limitations sheet, first-class
  deliverable at the day root (10 items), linked from the README and
  rendered on the dashboard.
- `data/raw/` — data.csv (4,424 rows, 495,642 B, md5-verified).
  `data/processed/` — 7 CSVs + students.sqlite (614,400 B).
  `screenshots/dashboard.png` — real capture (see below).
- `requirements.txt` (Day 25 pinned versions), `.gitignore` fixed
  (`*_synthetic.csv`, not `*_synthetic.json`).

## Verified numbers (all from the committed CSVs)

- 4,424 students; Target Graduate 2,209 (49.93%) / Dropout 1,421 (32.12%) /
  Enrolled 794 (17.95%); 0 missing, 0 duplicates.
- Signals: 1st-sem approved = 0 → 79.4% dropout (n=718); 2nd-sem grade = 0 →
  83.6% (n=870); tuition not up to date → 86.6% (n=528); debtor 62.0%;
  scholarship 12.2% vs 38.7%; gender F 25.1% vs M 45.1%; age 17–19 21.0% vs
  25–29 57.6% vs 30+ 54.1%.
- Chi-square: tuition χ²=814.76, V=0.429; age band χ²=404.91, V=0.303;
  scholarship χ²=266.32, V=0.245; debtor χ²=232.83, V=0.229; gender
  χ²=184.08, V=0.204; international p=0.49, V=0.010 (not significant);
  special needs p=0.85, V=0.003 (not significant).
- Classifiers (test n=885, 284 dropout): LR enrolment-only acc 0.801 /
  dropout-F1 0.636 / AUC 0.834; LR full acc 0.893 / F1 0.821 / AUC 0.929
  (tn 572, fp 29, fn 66, tp 218); DT enrolment-only acc 0.772 / F1 0.492 /
  AUC 0.776; DT full acc 0.860 / F1 0.765 / AUC 0.892.
  Three-class confusion (LR full): [[214, 31, 39], [43, 61, 55], [17, 20, 405]].
- Fairness (LR full, full scope): gender parity 0.199 / opportunity 0.071;
  age parity 0.388 / opportunity 0.271; scholarship 0.269 / 0.268; tuition
  0.721 / 0.322; debtor 0.400 / 0.163.
- Risk bands: low 2,579 (5.74% observed dropout); medium 624 (31.57%); high
  1,221 (27.60%, 88.12% observed dropout). At-risk factors among flagged:
  no scholarship 1,140; no 2nd-sem grade 737; age 25+ 594; no 1st-sem
  approved 571; tuition not up to date 481; debtor 317; evening 188.
  3 flagged students carry none of the seven factors (`none_listed`).
- Hand-validated by the coder: binary dropout rate 1,421/4,424 = 0.321203 =
  **32.12%**; flagged share 1,221/4,424 = 27.60%; flagged dropout
  1,076/1,221 = 88.12%.

## Gates passed (coder)

- `black --check` clean, `ruff check` clean, `mypy src tests` clean
  (strict-by-default, run from inside the day folder).
- `pytest --cov=src --cov-fail-under=30`: **51 passed** from the day
  folder AND from the repo root; coverage **80.27%** (day folder run
  80.48% before the final one-line app fix).
- Notebook `nbconvert` exit 0, 21 cells, 0 errors; also from a copy
  without `data/raw/`.
- Streamlit smoke on port 8502: HTTP 200 on `/` and `/_stcore/health`,
  real screenshot `screenshots/dashboard.png` 1280×6157, 841,204 bytes,
  md5 `907f0dfbbe8b311160b201d0e01813f3`, server killed, port verified free.
- Orchestrator `validate` **11/11** from the repo root.
- Offline `--offline` rebuild: all 8 processed files + `data_source.json`
  byte-identical; `data_source.json` left untouched.

## Defects fixed in-stage (5)

1. **pandas 3 `astype(str)` is `str` dtype, not `object`** (caught by the
   first live run): `_categorical_count` counted 0 categorical columns
   and StandardScaler choked on `'single'`. Fixed with
   `pd.api.types.is_string_dtype`.
2. **SQL verification tolerance:** `summaries.csv` rounds rates to 6
   decimals, so the 1e-9 SQL-vs-CSV comparison failed. Fixed to 1e-6
   (the rounding precision), matching the Day 25 precedent.
3. **Three-class split must stratify on Target, not on binary dropout:**
   the binary-stratified test set held 162 Enrolled / 439 Graduate, but
   the planner's reference matrix needs 159 / 442. `three_class_confusion`
   now splits stratified on the 3-class target; the matrix reproduces
   exactly ([[214,31,39],[43,61,55],[17,20,405]]).
4. **p-values rounded to 0.000000:** `float_format="%.6f"` collapsed
   p=3.3e-179 to 0. `inference.csv` now stores p-values as 3-significant-
   figure strings (e.g. `3.33e-179`, `0.491`), which read back as floats.
5. **App copy error:** the dashboard text said Enrolled was "68 of 159
   correct" (a leftover from the wrong-split computation); the matrix
   says 61. Fixed to 61 and the screenshot re-captured.
   Also fixed in-stage: chart label collisions (02 panel b, 03 panel b,
   04 confusion-matrix row labels), empty `risk_factors` reading back as
   NaN (now explicit `none_listed`), and the app's `ModuleNotFoundError:
   No module named 'src'` under Streamlit (day folder added to sys.path
   in `app.py`, same bootstrap as `tests/conftest.py`).

## Known gaps / cosmetic observations

- The at-risk and classifier tables in the dashboard are wider than the
  viewport, so right-hand columns are cut at the edge in the static
  screenshot (horizontally scrollable in the live app via `st.dataframe`)
  — same cosmetic note as Days 24/25, left as-is.
- Coverage misses are concentrated in `app.py` (0% — exercised by the
  smoke test, not by pytest, as expected) and `data_pipeline.py`
  (synthetic-fallback live path + `main()` error branches, lines 122,
  127–137, 148–152, 171, 618–636, 649–691) — untested branches, not failures.
- `~/workspace/day26_shot.py` (Playwright tall-viewport) and
  `~/workspace/day26_build_notebook.py` are build scratch, NOT part of
  the day folder and NOT to be pushed.

## Next role's first step

Tester: re-run every gate independently in the coder's venv — `pytest
--cov=src` (record the coverage number), `black --check`, `ruff check`,
`mypy src tests`, `nbconvert` on the notebook, pipeline `--offline`
(byte-identical check), Streamlit smoke on a fresh port (8503+) with an
independent screenshot re-capture, hand-validate one metric from the
committed CSVs (e.g. the binary dropout rate 32.12% = 1,421/4,424), and
check chart legibility by viewing the PNGs. Do NOT re-run a live
download; the committed CSVs are the frozen record.
