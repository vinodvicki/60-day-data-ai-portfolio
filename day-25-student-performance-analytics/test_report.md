# Test Report — Day 25 Student Performance Analytics

**Stage:** tester — independent re-verification in the coder's venv
(`.venv`, Python 3.12.3), 2026-12-02. No code was edited; defects are
reported below with exact locations for the optimizer.

## Gates

| Gate | Result |
|---|---|
| `py_compile src/*.py tests/*.py` | PASS |
| `black --check src tests` | PASS — 14 files unchanged |
| `ruff check src tests` | **FAIL — 1 error (D-1)** |
| `mypy src tests` | PASS — no issues in 14 source files |
| `pytest --cov=src --cov-fail-under=30` | PASS — **51 passed**, coverage **81.11%** (threshold 30) |
| Pipeline `--offline` | PASS — byte-identical: all 6 processed CSVs + `students.sqlite` + `data_source.json` (md5-checked before/after) |
| Notebook `nbconvert --execute` | PASS — exit 0, 20 cells, 0 error cells, 434,711 bytes |
| Streamlit smoke, port **8503** | PASS — HTTP 200 on `/` and `/_stcore/health` (`ok`); screenshot 1280×4637, 643,221 bytes, md5 `3b9eb7893ea8d914ec6103b85a0d1c90` — **byte-identical to the committed `screenshots/dashboard.png`**; server killed, port verified free |
| Orchestrator validate | Not re-run by the tester (coder: 11/11; no tree change since) |
| Chart legibility | PASS — all 4 charts viewed; every label/count legible (see below) |

## Hand validation (independent recomputation from the raw CSVs)

55 checks recomputed with plain pandas/numpy/scipy (NOT the day's `src`
modules): **53 pass, 2 fail** — both fails are the same root cause (D-2).

- **Hand-validated metric — combined pass rate: 77.97% (814/1,044).**
  Recomputed from the raw files: mat 265/395 = 67.09%, por 549/649 =
  84.59%, combined 814/1,044 = 77.97%. Matches the README, the
  dashboard KPIs and `summaries.csv`.
- Also confirmed: G3 means 10.42 / 11.91 / 11.34; G3 sum 11,841; G3 = 0
  total 53 (38 mat + 15 por), all 53 with G1 > 0, 20 also with G2 = 0,
  33 with both > 0; fail rate excluding G3 = 0 is 17.86% (177/991).
- Correlations (combined): G1 +0.809, G2 +0.911, absences −0.046,
  studytime +0.162 — all match `correlations.csv` (n = 1,044 each).
- Group means: studytime 1 → 10.58, 3 → 12.49; failures 0 → 12.06,
  3 → 6.80; absence band 1–5 → 11.91 (n = 368); 21+ band n = 23.
- At-risk rule recomputed from raw: 258 flagged (140 Mathematics, 118
  Portuguese), 28 flagged-but-passing — matches `at_risk.csv`.
- Classifier metrics from `classifier_metrics.csv`: LR G1+G2 acc 0.928 /
  AUC 0.972 / fail-F1 0.835; DT G1+G2 acc 0.943 — match the plan.
- Inference from `inference.csv`: ANOVA failures F = 68.43, eta² = 0.165;
  chi-square higher χ² = 47.94; OLS G2 coef 0.96.
- `summaries.csv` spot check: studytime 2, Combined — mean 11.34, n = 503.

## Defects

### D-1 — ruff F401: unused `pandas` import in `tests/test_smoke.py:35` (gate failure)

`ruff check` fails with one error: `tests/test_smoke.py:35:22: F401
[*] 'pandas' imported but unused`. Cause: the coder's last edit removed
the `students = pd.read_csv(...)` line from
`test_readme_numbers_match_csvs` but left the `import pandas as pd`
inside the function. Pytest still passes 51/51; the lint gate does not.
**Fix:** delete the unused import (optimizer, one line).

### D-2 — "382 overlapping students" is a merge-row count, not a distinct-student count (accuracy)

The canonical 13-attribute inner merge produces **382 rows**, but the
13-attribute key is not unique within each file:

- mat: 395 rows, **391 distinct keys** (4 duplicated rows).
- por: 649 rows, **637 distinct keys** (12 duplicated rows).
- Distinct shared key values: **366** (not 382); 8 shared key values
  have multiplicity > 1 in one or both files.
- Unique students by distinct keys: 391 + 637 − 366 = **662** — the
  headline 662 is correct under both methods (395 + 649 − 382 = 662),
  because the 16 duplicate rows cancel exactly.

So "382 students appear in both subjects" overstates the overlap by 16:
**366 distinct students appear in both files; the merge yields 382
rows.** Files stating the 382-as-students claim: `src/app.py:56`,
`README.md:24,187,202`, `data/README.md:42,45`,
`outputs/insights_summary.md:108,116`, `research_brief.md:44,45,147,163,174`,
`plan.md:67,117,364,458,585,595,650,652`, the notebook, and
`tests/test_pipeline.py:29,62–63` (`EXPECTED_OVERLAP = 382`,
`test_canonical_merge_key_reproduces_382`). `data_source.json` records
`students_in_both_files: 382` (merge-row count).
**Fix (optimizer):** reword to "366 distinct students appear in both
files (382 merged rows)" wherever the claim is about students; keep 382
labelled as the merge-row count; add a test pinning distinct overlap 366
alongside the 382 merge-row assertion; update `data_source.json` wording
or add the distinct count. The 662 unique-student headline needs no
change.

### D-3 — Dashboard p-values render as "0.00e+00" (cosmetic)

`correlations.csv` rounds p-values to 6 decimals (0.000000), so the
dashboard's scientific-notation format shows "0.00e+00" for G1/G2/
studytime. Correct but unreadable. **Fix (optimizer):** display "<0.001"
(or keep more decimals in the CSV) — cosmetic only.

### D-4 — Streamlit deprecation warning in the server log (minor)

`/tmp/day25_streamlit8503.log`: "`use_container_width` will be removed
after 2025-12-31. For `use_container_width=True`, use
`width='stretch'`." The app works on pinned Streamlit 1.67.0; this is a
forward-compat warning. **Fix (optimizer):** switch the `st.dataframe`
calls to `width="stretch"` if that parameter exists in 1.67.0, else leave
and note it. (The `inotify watch limit reached` traceback in the same log
is an environment watchdog quirk, not an app defect — the app served
HTTP 200 throughout.)

### D-5 — At-risk table `risk_factors` column cut at the right edge in the static screenshot (cosmetic, already noted by the coder)

Horizontally scrollable in the live app (`st.dataframe`); no fix needed
for the push. Left as-is.

## Chart legibility (viewed independently)

- **01 grade distribution** — legible; pass lines, counts (265/395,
  549/649), G3 = 0 callouts (38 / 15) all visible.
- **02 relationships** — legible; scatter + absence-band means with CIs,
  all labels above CI tops, r = 0.91 / linear r = −0.05 annotations clear.
- **03 group means** — legible; all means + n labels visible; the 21+
  absence band's tall CI is drawn to scale.
- **04 classifier** — legible; all confusion counts visible (38, 8, 7,
  156 / 38, 8, 4, 159), legend clear of the bars, ROC legend readable.
- **Dashboard screenshot** — renders fully: KPIs (1,044 / 11.34 / 78.0% /
  230 / 258), all 4 charts, correlation + classifier tables, at-risk
  table with questions, all 9 limitations, footer attribution.

## Coverage notes

Uncovered lines are concentrated in `data_pipeline.py` (synthetic fallback
generator + `main()` live path) and `stats.py:50,87` — untested branches,
not failures. `app.py` is exercised by the smoke test, not pytest, as
expected.

## Next role's first step

Optimizer: fix D-1 (delete the unused import), then D-2 (reword the
382 claim to 366 distinct / 382 merged rows in every file listed above,
add the 366 test, update `data_source.json`), then D-3/D-4 if the
`width="stretch"` parameter exists in pinned Streamlit 1.67.0. After any
change, re-run `pytest --cov=src`, `black --check`, `ruff check`,
`mypy src tests`, and re-capture the dashboard screenshot on a fresh
port if `app.py` changed (the committed screenshot must match the final
app).
