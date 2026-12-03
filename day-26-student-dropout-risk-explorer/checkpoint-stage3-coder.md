# Checkpoint — Stage 3 (Coder), Day 26

**Stage:** 3 of 6 — coder. **Status:** COMPLETE, 2026-12-03.
**Day folder:** `day-26-student-dropout-risk-explorer/`

## Files changed (created by this stage)

- `src/data_pipeline.py`, `src/stats.py`, `src/classify.py`,
  `src/fairness.py`, `src/sql_queries.py`, `src/make_charts.py`,
  `src/app.py`, `src/requirements.txt`
- `tests/conftest.py`, `tests/test_pipeline.py`, `tests/test_stats.py`,
  `tests/test_classify.py`, `tests/test_fairness.py`, `tests/test_sql.py`,
  `tests/test_make_charts.py`, `tests/test_smoke.py`
- `notebooks/analysis.ipynb` (21 cells)
- `data/raw/data.csv`, `data/processed/` (7 CSVs + `students.sqlite`),
  `data/data_source.json`, `data/README.md`
- `outputs/charts/` (4 PNGs), `outputs/insights_summary.md`
- `README.md`, `ETHICS_AND_LIMITATIONS.md`, `requirements.txt`,
  `.gitignore` (`*_synthetic.csv`)
- `screenshots/dashboard.png`, `coder_handoff.md`, this checkpoint
- Build scratch (NOT in the day folder, NOT to be pushed):
  `~/workspace/day26_shot.py`, `~/workspace/day26_build_notebook.py`

## Gate result

- `black --check` clean; `ruff check` clean; `mypy src tests` clean
  (strict-by-default, from inside the day folder).
- `pytest --cov=src --cov-fail-under=30`: **51 passed**, coverage
  **80.27%**, from the day folder AND from the repo root.
- Notebook `nbconvert` exit 0, 21 cells, 0 errors; also from a copy
  without `data/raw/`.
- Streamlit smoke on port 8502: HTTP 200 on `/` and `/_stcore/health`,
  real screenshot `screenshots/dashboard.png` (1280×6157, 841,204 bytes,
  md5 `907f0dfbbe8b311160b201d0e01813f3`), server killed, port verified free.
- Orchestrator `validate`: **11/11**.
- Pipeline `--offline` reproduces all processed files byte-identically;
  `data_source.json` never clobbered.
- Hand-validated by the coder: binary dropout rate 1,421/4,424 = 32.12%.

## Headline numbers

4,424 students; Dropout 1,421 (32.12%); LR full AUC 0.929, dropout F1
0.821; flagged high-risk 1,221 (27.60%), 88.12% observed dropout;
gender parity 0.199 / opportunity 0.071.

## Next role

Tester — see `coder_handoff.md` ("Next role's first step").
