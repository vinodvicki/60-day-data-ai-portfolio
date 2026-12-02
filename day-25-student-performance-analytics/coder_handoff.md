# Coder Handoff — Day 25 Student Performance Analytics

**Stage:** coder — COMPLETE, 2026-12-02.
**Venv:** `.venv` (Python 3.12.3) with Day 24's pinned versions (pandas 3.1.1,
numpy 2.5.5, matplotlib 3.11.2, scikit-learn 1.9.1, scipy 1.18.1, streamlit
1.67.0, requests 2.34.2, pytest 9.2.0, pytest-cov 7.1.0, jupyter 1.1.1,
nbformat 5.11.1, ruff 0.17.4, black 26.10.1, mypy 2.4.1).

## What was produced

- `src/data_pipeline.py` — live fetch (one GET, md5-verified, unzip twice),
  6 frozen processed CSVs + `students.sqlite` + `data_source.json`;
  `--live | --offline | --use-cache`; synthetic fallback (seed 42, never
  used — live data verified).
- `src/stats.py` — Pearson r + Fisher-z CI, group means + CIs, ANOVA,
  Kruskal–Wallis, chi-square + Cramér's V, OLS via numpy lstsq, grade /
  absence bands, at-risk rule, intervention-question templates.
- `src/classify.py` — logistic regression + decision tree (max_depth=3),
  G1+G2 and G1-only variants, stratified 80/20, seed 42.
- `src/sql_queries.py` — the 4 canonical SQL queries + `run_queries()`.
- `src/make_charts.py` — 4 charts (1280 px wide).
- `src/app.py` — Streamlit dashboard (subject toggle, KPIs, grade /
  relationships / group-means / classifier / at-risk + questions /
  limitations panels).
- `notebooks/analysis.ipynb` — 20 cells, executes with 0 errors, including
  from a copy without `data/raw/`.
- `tests/` — 6 files (conftest, pipeline, stats, classify, sql,
  make_charts, smoke), 51 tests.
- `README.md`, `data/README.md`, `outputs/insights_summary.md` — all filled
  in, charts embedded in the README Visuals section.
- `data/raw/` — student-mat.csv (395), student-por.csv (649), student.txt,
  student-merge.R. `data/processed/` — 6 CSVs + students.sqlite (155,648 B).
  `screenshots/dashboard.png` — real capture (see below).
- `requirements.txt` (Day 24 pinned versions), `.gitignore` fixed
  (`*_synthetic.csv`, not `*_synthetic.json`).

## Verified numbers (all from the committed CSVs)

- 1,044 subject-records; 662 unique students (382 overlap, canonical
  13-attribute key). Pass 67.09% / 84.59% / 77.97% combined; fail 230
  (22.03%, 17.86% without G3=0). G3 means 10.42 / 11.91 / 11.34.
- Correlations (combined): G1 +0.809, G2 +0.911, absences −0.046
  (p=0.14, not significant), studytime +0.162.
- ANOVA: studytime F=10.37, eta²=0.029; failures F=68.43, eta²=0.165.
  Chi-square: schoolsup p=0.31, higher p=4.4e-12. OLS R²=0.835.
- Classifiers (test n=209, 46 fail): LR G1+G2 acc 0.928 / fail-F1 0.835 /
  AUC 0.972; DT G1+G2 acc 0.943 / fail-F1 0.864 / AUC 0.970; G1-only
  weaker (AUC 0.929 / 0.911).
- At-risk: 258/1,044 (24.71%); 140 Mathematics, 118 Portuguese; 28
  flagged-but-passing. G3=0: 53 (all G1>0; 20 also G2=0; 33 both >0).

## Gates passed (coder)

- `black --check` clean, `ruff check` clean, `mypy src tests` clean
  (strict-by-default, run from inside the day folder).
- `pytest --cov=src --cov-fail-under=30`: **51 passed** from the day
  folder AND from the repo root; coverage **81.02%**.
- Notebook `nbconvert` exit 0, 20 cells, 0 errors; also from a copy
  without `data/raw/`.
- Streamlit smoke on port 8502: HTTP 200 on `/` and `/_stcore/health`,
  real screenshot `screenshots/dashboard.png` 1280×4637, 643,221 bytes,
  md5 `3b9eb7893ea8d914ec6103b85a0d1c90`, server killed, port verified free.
- Orchestrator `validate` **11/11** from inside the day folder.

## Defects fixed in-stage (3)

1. **G3=0 claim was wrong in the brief/plan** (caught by
   `test_derived_columns`): the brief said all 53 G3=0 students had
   G1, G2 > 0 — in fact 20 also have G2 = 0; only 33 have both > 0.
   Fixed everywhere (brief §1.5/§5/§7/§8, plan §0/§3.1, README,
   data/README, insights, app.py, stats.py question template, notebook,
   at_risk.csv regenerated). New test pins 53 / 20 / 33.
2. **`iterrows()` upcast trap (twice):** int group levels became 1.0 in
   summaries.csv (fixed with `_level_str`), and the SQL verification
   compared int SQL values against float-upcast rows (fixed with the same
   normaliser on both sides).
3. **Chart label defects (viewed, not assumed):** chart 03/02 labels
   overlapped error bars (moved above CI high); chart 04 grouped bars
   overlapped across groups and the legend covered the DT bar + its 159
   label (narrowed bars, moved legend to upper left, widened xlim).

## Known gaps / cosmetic observations

- The at-risk table in the dashboard is wider than the viewport, so the
  `risk_factors` column is cut at the right edge in the static screenshot
  (horizontally scrollable in the live app via `st.dataframe`) — same
  cosmetic note as Day 24, left as-is.
- Coverage misses are concentrated in `data_pipeline.py` (synthetic
  fallback generator + `main()` live path, lines 391–411, 481–534) and
  `stats.py:50,87` — untested branches, not failures.
- `~/workspace/day25_shot.py` (Playwright tall-viewport) and
  `~/workspace/day25_build_notebook.py` are build scratch, NOT part of
  the day folder and NOT to be pushed.

## Next role's first step

Tester: re-run every gate independently in the coder's venv — `pytest
--cov=src` (record the coverage number), `black --check`, `ruff check`,
`mypy src tests`, `nbconvert` on the notebook, pipeline `--offline`
(byte-identical check), Streamlit smoke on a fresh port (8503+) with an
independent screenshot re-capture, hand-validate one metric from the
committed CSVs, and check chart legibility by viewing the PNGs. Do NOT
re-run a live download; the committed CSVs are the frozen record.
