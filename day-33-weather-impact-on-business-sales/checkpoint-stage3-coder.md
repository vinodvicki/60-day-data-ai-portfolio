# Checkpoint — Stage 3 (Coder), Day 33: Weather Impact On Business Sales

**Stage:** 3 — Coder. **Date:** 2026-12-10. **Status:** COMPLETE, all gates pass.

## What was built

Day 33 in `~/workspace/goals/60-day-data-ai-portfolio/day-33-weather-impact-on-business-sales/`,
exactly the plan's §4 file tree, nothing extra. Live data (no synthetic fallback
used): NOAA nClimDiv state files, vintage `20261207` (read live from
`procdate.txt`), plus FRED RSXFS / MSRSCATOTAL / MSRSCA445 / MSRSCA448.

Files written/changed in this stage:

- `src/data_pipeline.py` — procdate read, nClimDiv state-layout parse
  (element chars 5–6, year chars 7–10), 1991–2020 normals (period code 0010),
  FRED fetch, anomalies + YoY changes, joins, Fisher-z CIs, Spearman via ranks,
  lags −2…+2 with placebo direction, flag comparisons (Welch CIs), subsector
  contrast, extreme months, seasonal-naive baseline, synthetic fallback,
  offline rebuild. CLI: live / `--offline` / `--synthetic`.
- `src/make_charts.py` — exactly the 5 plan §6 matplotlib charts.
- `src/app.py` — Streamlit dashboard (reads only processed CSVs + charts).
- `src/__init__.py` — unchanged scaffold (docstring only).
- `tests/conftest.py`, `tests/test_pipeline.py`, `tests/test_make_charts.py`,
  `tests/test_smoke.py` (replaces scaffold), `tests/test_offline.py`.
- `notebooks/analysis.ipynb` — 18 cells, independent recomputation of the
  headline r + Fisher CI from the pair CSVs, `_find_root()` from the notebook
  location.
- `README.md`, `data/README.md`, `outputs/insights_summary.md` — written from
  the committed CSVs only.
- `requirements.txt` — updated to the plan §5.15 pins (numpy 2.5.5,
  streamlit 1.67.0, pytest-cov 7.1.0; scaffold had stale Day 1 pins).
- `.gitignore` — fixed to the plan §5.17 list (added `data/raw/climdiv-*` and
  `.ruff_cache/`); diffed line-for-line against the plan, 18/18 lines match.
- `data/raw/fred_*.csv` (4 committed FRED CSVs), `data/processed/*.csv` (8 files),
  `data/data_source.json` (live fetch record).
- `outputs/charts/*.png` (5 charts), `screenshots/dashboard.png` (real capture).
- `.venv/` — working venv with pinned deps installed (plus playwright, used only
  for the dashboard screenshot; not in `requirements.txt`).

## Gate results (exact numbers)

- **pytest:** 38 passed, 0 failed. Coverage **66.67%** (threshold 30,
  `--cov=src --cov-fail-under=30`). ONE pinned figure: 66.67%.
- **black:** `black --check src tests` clean (9 files).
- **ruff:** `ruff check src tests` clean.
- **mypy:** `python -m mypy src tests` from inside the day folder — clean,
  "Success: no issues found in 9 source files".
- **Notebook:** `nbconvert --execute notebooks/analysis.ipynb` exit 0,
  18 cells, 0 error cells. Independent recomputation matches
  `association_summary.csv` on all 12 headline checks. Copy executed from
  outside the project fails with a clear `FileNotFoundError` (Day 1 lesson e).
- **Pipeline:** live run exit 0 (national n=417, California n=92,
  procdate 20261207). `--offline` reproduces all 8 processed CSVs
  **byte-identically** (md5-verified, twice) and leaves `data_source.json`
  untouched (md5-verified).
- **Streamlit smoke:** port **8502** — GET `/` 200, GET `/_stcore/health`
  200 ("ok"), clean server log. Real full-page screenshot
  `screenshots/dashboard.png`, **1440×7000, 1,222,223 bytes**,
  md5 `c17de14cc14666807b5f579edb4a0037`. Server killed, port 8502 verified
  free afterwards.
- **Hand validation (one metric, by hand):** California July 2026 tmax
  anomaly from the raw source files: raw tmax 92.00 °F minus 1991–2020
  normal 90.90 °F = **+1.10 °F** by hand; stored value in
  `weather_monthly.csv` **+1.10 °F**; **diff = 0.0**. Recorded in
  `data/README.md`.
- **Orchestrator validate:** **11/11** from inside the day folder.
- **Data budget:** committed data 241,661 bytes total (processed 217,564 +
  raw FRED 11,881 + docs) — under 1 MB. No validator exemption needed.
- **`.gitignore` diff:** 18/18 lines identical to plan §5.17.

## Headline findings (exact numbers, ex-pandemic window unless stated)

- **Verdict (both pairs): no weather signal strong enough to plan on.**
  Signal bar |r| ≥ 0.3 AND 95% CI excludes 0, ex-pandemic — cleared by
  neither pair.
- **National** (RSXFS MoM % vs tmax anomaly, n=393 ex-pandemic):
  r = 0.08, 95% CI [−0.01, 0.18], Spearman ρ = 0.08. pcpn anomaly:
  r = −0.04 [−0.14, 0.06]. Hot months +0.12 pp [−0.13, +0.36] (n=71);
  cold −0.06 pp; wet +0.23 pp; dry +0.50 pp on n=2 only.
- **California** (MSRS YoY % vs YoY tmax change, n=68 ex-pandemic):
  r = 0.01 [−0.23, 0.25]; YoY pcpn change r = −0.07 [−0.30, 0.17].
  Robustness (anomaly): tmax r = 0.24 [0.00, 0.45]; pcpn r = −0.36
  [−0.55, −0.13] — clears the bar on the robustness measure only, does not
  replicate on the primary measure (r = −0.07), Spearman only −0.17.
  Cold months −1.65 pp [−3.29, −0.02] (n=14) — the one flag CI excluding 0.
- **Subsectors** (ex-pandemic, tmax YoY change): total r = 0.01; food &
  beverage (445) r = 0.19 [−0.05, 0.41]; clothing (448) r = 0.27
  [0.04, 0.48].
- **Placebo flag:** national pcpn anomaly at lag +2 (sales leading weather)
  r = 0.11 [0.01, 0.21] ex-pandemic — a seasonal artefact flag.
- **Baseline:** national seasonal-naive MAE 1.13 pp vs no-change MAE
  0.81 pp (n=381, ex-pandemic) — the naive benchmark loses to doing
  nothing. California naive MAE 2.99 pp, identical to no-change by
  construction.
- **Measured counts vs brief:** national pair is **417** months
  (1992-02 – 2026-10), not 406 — 406 is the YoY window (1993-01 –
  2026-10); the primary MoM analysis uses 417. Dropped months: national
  `["1992-01"]` only; California none. MSRSCA448 has 7 genuinely missing
  FRED values (2020-05, 2020-08, 2021-04/05/07/08/09); full-window n=85.

## Defects found and fixed in-stage

1. **Dropped-months bug (pipeline):** the California dropped list wrongly
   spanned 1992–2018 because the pivot index included RSXFS months. Fixed
   by restricting the California sales frame to months with an MSRSCATOTAL
   value. Dropped list now `[]` for California, `["1992-01"]` national.
2. **Offline rebuild bug 1:** `pd.read_csv` parses area `"004"` as int `4`,
   so the area filter matched nothing (both pairs n=0 offline). Fixed with
   `dtype={"area": str}` + `str.zfill(3)` on the offline read.
3. **Offline rebuild bug 2 (stale md5 record):** first byte-identity check
   compared against md5s recorded from a broken offline run; re-recorded
   from the live run and re-verified — byte-identical.
4. **Decision-chart layout:** verdict boxes overlapped panels and
   annotations clipped. Rebuilt with a GridSpec text row and right-aligned
   value labels.
5. **Lag chart shading:** `axhspan` shaded y 0.5–2.5 instead of the placebo
   x-region; changed to `axvspan(0.5, 2.5)`.
6. **Synthetic-mode crash 1:** boolean-masking an empty object-dtype
   pandemic column drops all columns in pandas 3 (`KeyError: 'weather'`).
   Fixed with `.astype(bool)` on all five pandemic-mask sites; added a
   regression test (empty pair → NaN rows, null verdicts, no crash).
7. **Synthetic-mode crash 2:** decision chart called `set_xlim` on NaN flag
   diffs from the absent national pair. Fixed by skipping non-finite flag
   rows; added a regression test.
8. **Smoke-test failures:** attribution lines and the approved negation
   sentence were split across source lines, so exact-string assertions
   failed. Joined them onto single lines; hardened the causal grep to
   normalise case + whitespace.
9. **Notebook bug:** missing list brackets in the verdict cell
   (`["pair", "verdict"]`); fixed, re-executed clean.
10. **Orchestrator validate 10/11:** the data-size rule counts the working
    tree, including the git-ignored nClimDiv cache (data/ = 4,235 KB).
    Per plan §5.17 ("the fix is to remove the file"), removed the five
    git-ignored cache files from `data/raw/` (re-downloadable at build
    time; the live pipeline already proved re-download works). Validate is
    now **11/11**; data/ = 242 KB. The offline rebuild does not need the
    cache. Note for the tester: a live pipeline re-run will re-download
    the cache into `data/raw/` — remove it again before the final validate
    if that run happens.

## Known gaps / notes for the tester

- The normals files are 113,680 bytes each (not 1,255,380 — only the three
  data files are that size); the normals period code 0010 = 1991–2020 was
  confirmed against the official normals readme.
- The synthetic fallback was verified end-to-end in a scratch copy
  (pipeline + all 5 charts build; `synthetic: true, seed: 42`, national
  pair absent by design). The deliverable tree holds the live build.
- `weather_monthly.csv` has 3,168 rows (plan estimated ~800; the plan's
  arithmetic was short — 2 areas × 132 years × 12 months), so it is
  136,899 bytes rather than the plan's < 100 KB estimate. Total committed
  data is still 241,661 bytes, well under the 1 MB budget.
- Playwright is installed in `.venv` (screenshot tooling only, not in
  `requirements.txt`); the screenshot script lives at
  `~/workspace/day33-screenshot.py` and the notebook builder at
  `~/workspace/day33-build-notebook.py`.

## Next role's first step (tester)

Run `pytest --cov=src --cov-fail-under=30` in the coder's `.venv`, then the
mandatory Streamlit smoke on a fresh port 8502+ with a real screenshot,
and the manual validation of one metric from the committed CSVs.
