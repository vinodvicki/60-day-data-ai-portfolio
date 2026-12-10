# Test Report — Day 33: Weather Impact On Business Sales (Stage 4, Tester)

**Date:** 2026-12-10. **Tester:** stage 4. **Verdict: CONDITIONAL PASS** — all gates
pass; one wrong published number in `outputs/insights_summary.md` (defect D1,
exact numbers below) plus one minor rounding inconsistency (D2). Both are
one-line fixes for the optimizer; nothing structural, no code defect.

## 1. Lint / types / compile

- `py_compile` on all `src/*.py` + `tests/*.py`: **OK**.
- `black --check src tests`: clean — "9 files would be left unchanged".
- `ruff check src tests`: clean — "All checks passed!".
- `python -m mypy src tests` (from inside the day folder): clean —
  "Success: no issues found in 9 source files".

## 2. Tests

- `pytest --cov=src --cov-fail-under=30`: **38 passed, 0 failed** in 21.11 s.
  Coverage **66.67%** (threshold 30 — ONE pinned figure, matches coder claim
  exactly). Coverage split: `data_pipeline.py` 68%, `make_charts.py` 94%,
  `app.py` 0% (expected — exercised by the smoke gate, not pytest).

## 3. Offline pipeline reproducibility

- Recorded md5s of all 8 processed CSVs + `data/data_source.json`, ran
  `python src/data_pipeline.py --offline` (exit 0;
  weather_monthly 3168, sales_monthly 694, national_pair 417,
  california_pair 92, association_summary 98, extreme_months 60,
  subsector_correlations 12, baseline_benchmark 2 rows).
- **All 8 processed CSVs reproduced byte-identically** (md5-verified);
  `data_source.json` untouched (md5 `f6007f9ae88afc855107397076a79ca6` before
  and after). No live pipeline re-run was needed, so no nClimDiv cache was
  re-downloaded and `data/raw/` still holds only the 4 committed FRED CSVs.

## 4. Notebook

- `jupyter nbconvert --execute notebooks/analysis.ipynb` (run in place from
  the day folder): exit 0, **18 cells, 0 error cells**.
- The notebook's independent recomputation of the headline r + Fisher CI
  matches `association_summary.csv` on **all 12 checks** (e.g. national
  tmax ex-pandemic r = +0.084 [−0.015, +0.181], n = 393; California pcpn
  anomaly ex-pandemic r = −0.361 [−0.552, −0.134], n = 68).
- A copy executed from `~/workspace` fails with the intended clear
  `FileNotFoundError` from `_find_root()` (Day 1 lesson e) — expected
  behaviour, not a defect; all downstream cells then fail only as a
  cascade of that first error.

## 5. Streamlit smoke gate (mandatory)

- Port **8503** (fresh; coder used 8502): `streamlit run src/app.py`.
- GET `/` → **200**; GET `/_stcore/health` → **200** (`ok`).
  Server log clean (no error/traceback/exception lines).
- Real full-page screenshot captured to `screenshots/dashboard.png`:
  **1440×7000, 1,222,237 bytes**, md5
  `02ba3be4b679b0575b990a4a87cb9846`. **Not byte-identical** to the coder's
  capture (1,222,223 bytes, md5 `c17de14cc14666807b5f579edb4a0037`) — 14-byte
  difference; visually inspected, the content is the same render
  (title, attribution, "Association, not causation" banner, KPI row
  0.08 / 0.01 / 417 / 92, all 5 charts, pair explorer r 0.084
  [−0.015, 0.181] n = 393, extreme-months table, baseline table,
  methodology footer). A live render is not expected to be byte-stable;
  this is not a defect.
- Server killed; **port 8503 verified free** afterwards (no listener,
  connection refused).

## 6. Hand validation (independent, no `src` imports)

Script: `~/workspace/day33-tester-handval.py` (plain numpy/pandas).

- **RSXFS MoM % Oct 2026 from the committed raw FRED CSV:**
  Sep 2026 = 653,943, Oct 2026 = 655,299 → hand MoM % = **0.2074%**;
  stored in `national_pair.csv` = **0.21%** (2 dp). Diff −0.0026 = rounding
  only. ✓
- **National tmax-anomaly vs RSXFS MoM % ex-pandemic, recomputed from
  `national_pair.csv`:** hand r = **0.0836**, 95% CI **[−0.0155, 0.1810]**,
  n = **393**; `association_summary.csv` says r = 0.084, CI [−0.015, 0.181],
  n = 393. Diffs ≤ 0.0005 = rounding only. ✓
- **CA July 2026 tmax anomaly:** `weather_monthly.csv` stores tmax
  **92.00 °F**, anomaly **+1.10 °F**; plan §3.2 quotes the researcher-verified
  raw nClimDiv row `0040272026 … 92.00 …` for July 2026, so the stored value
  matches the raw source exactly (diff 0.0); implied 1991–2020 July normal
  = 90.90 °F. ✓ (Confirms the coder's hand-validation independently.)

## 7. Chart legibility (all 5 opened and read)

- **01_decision_chart.png** — two separate panels (national / California,
  never pooled), signal bar printed ("|r| >= 0.3 and 95% CI excludes 0
  (ex-pandemic window)"), null-result verdict + "plan on calendar/season"
  action in both verdict boxes, association-only wording. Legible, no
  overlap/clipping. Values match the CSVs (national hot +0.12 [−0.13, +0.36]
  n=71; CA cold −1.65 [−3.29, −0.02] n=14).
- **02_anomaly_vs_sales.png** — 4 panels, pandemic months in red, MSRS
  caveat + association wording in the source line. Legible.
- **03_lag_correlations.png** — lags −2…+2, CI whiskers, placebo region
  (lags +1/+2) shaded and labelled. Legible.
- **04_time_series.png** — dual-axis, pandemic window shaded in both
  panels. Legible. (Nit: the weather line has no legend entry; the right
  axis label "Weather (°F)" identifies it.)
- **05_subsector_contrast.png** — total / 445 / 448 bars with CI whiskers
  for tmax and pcpn YoY change, MSRS caveat in the source line. Legible.
  Values match `subsector_correlations.csv` (448 tmax 0.27 [0.04, 0.48]).
- All 5 charts **and** `screenshots/dashboard.png` are embedded in the day
  README Visuals section (verified by grep; the smoke test also asserts
  this and passes).

## 8. Published-number spot-check (README + insights vs committed CSVs)

Every headline number below was checked against `data/processed/*.csv`.
All verified **except D1/D2**:

| Number (as published) | CSV value | Result |
|---|---|---|
| National tmax r = 0.08 [−0.01, 0.18], n = 393 ex-pandemic | 0.084, [−0.015, 0.181], 393 | ✓ |
| National pcpn r = −0.04 [−0.14, 0.06] ex-pandemic | −0.037, [−0.135, 0.062] | ✓ |
| CA tmax YoY r = 0.01 [−0.23, 0.25], n = 68 ex-pandemic | 0.010, [−0.229, 0.248], 68 | ✓ |
| CA pcpn YoY r = −0.07 [−0.30, 0.17] ex-pandemic | −0.069, [−0.302, 0.172] | ✓ |
| CA pcpn anomaly r = −0.36 [−0.55, −0.13] ex-pandemic | −0.361, [−0.552, −0.134] | ✓ |
| CA tmax anomaly r = 0.24 [0.00, 0.45] ex-pandemic | 0.241, [0.002, 0.453] | ✓ |
| Clothing 448 r = 0.27 [0.04, 0.48]; 445 r = 0.19 [−0.05, 0.41] | 0.273 [0.037, 0.480]; 0.190 [−0.051, 0.409] | ✓ |
| CA cold months −1.65 pp [−3.29, −0.02], n = 14 | −1.65, [−3.29, −0.02], 14 | ✓ |
| All 8 ex-pandemic flag diffs (hot/cold/wet/dry × 2 pairs) | match exactly | ✓ |
| Placebo national pcpn lag +2 r = 0.11 [0.01, 0.21] | 0.112, [0.013, 0.209] | ✓ |
| National tmax lag −1 r = −0.14 [−0.23, −0.04] | −0.136, [−0.232, −0.038] | ✓ |
| CA tmax anomaly lag −1 r = 0.27 [0.04, 0.48] | 0.274, [0.036, 0.482] | ✓ |
| Baseline national naive MAE 1.13 / RMSE 1.60 vs no-change 0.81 / 1.11, n = 381 | 1.128 / 1.596 / 0.807 / 1.110, 381 | ✓ |
| Baseline CA naive MAE 2.99 / RMSE 4.07, n = 68 | 2.994 / 4.070, 68 | ✓ |
| CA dry full-window +10.62 pp, 15 flagged months | 10.62, 15 | ✓ |
| Extreme months: hottest national 2026-03 +9.1 °F, +1.86%; 2012-03 +7.6, +0.40%; hottest CA 2026-03 +12.9, +3.6%; wettest CA 2019-02 +4.69 in, −8.1 °F, +0.5% | match `extreme_months.csv` | ✓ |
| National tmax **full-window** CI | **see D1** | ✗ |

**Headline findings verified:** yes — the null result stands on both pairs
(no association clears |r| ≥ 0.3 with CI excluding 0, ex-pandemic);
secondary hints (CA pcpn anomaly −0.36, clothing 0.27, CA cold months
−1.65 pp, placebo pcpn lag +2 0.11) all check out against the CSVs.

## 9. Causal-language check

- Grep for `caused|causes|drives sales|effect of weather on sales` across
  `README.md`, `outputs/`, `src/`, `notebooks/`, `data/README.md`: **clean**
  except the single approved negation sentence ("this does not show that
  weather caused sales to move"). Hits in `plan.md` / `research_brief.md`
  are meta-discussion of the rule itself (quoted/negated), not deliverable
  claims. The smoke test's causal grep passes (38 passed).

## 10. Orchestrator validate

- Run from inside the portfolio root (`python3 agents/orchestrator.py
  --day 33 validate`): **11/11 checks passed** (README, provenance,
  5 charts, insights 3 findings + recommendation, 4 test files, pinned
  deps, `.gitignore` does not exclude `data/`, no credentials, data-size
  rule — data/ = 242 KB, dashboard screenshot present, pytest 38 passed).

## 11. `.gitignore` / provenance / synthetic

- `.gitignore` matches plan §5.17 line-for-line (18 lines incl. comments);
  ignores `data/raw/climdiv-*` and `data/raw/*_synthetic.json`, does NOT
  exclude `data/` or the FRED CSVs.
- `data/data_source.json`: `synthetic: false`, `seed: null`,
  `fallback_route: "live"`, `procdate: "20261207"`,
  `months_joined_national: 417`, `months_joined_california: 92`.
- No synthetic files exist anywhere in the day folder (outside `.venv`).
- Committed data total **241,661 bytes** (< 1 MB). No file > 1 MB
  committed (largest is the dashboard screenshot at 1,222,237 bytes —
  an image, not data; the validator's data-size rule covers `data/`).

## Defects

### D1 — WRONG full-window CI for national tmax in `outputs/insights_summary.md` (lines 23–24)

- Published (Finding 1): "tmax anomaly vs RSXFS MoM %: r = 0.08
  **[−0.01, 0.18]**, n = 417 full window; r = 0.08 [−0.02, 0.18], n = 393
  ex-pandemic."
- `association_summary.csv` (national, tmax_anomaly, lag 0): full window
  r = **0.078**, CI **[−0.018, 0.173]**, n = 417; ex-pandemic r = 0.084,
  CI [−0.015, 0.181], n = 393.
- Correct 2-dp rendering of the full-window CI is **[−0.02, 0.17]**; the
  published [−0.01, 0.18] is the ex-pandemic CI pasted into the
  full-window slot — wrong on both bounds. The notebook's independent
  recomputation confirms the CSV values (full r = +0.078 [−0.018, +0.173]).
- Fix: change line 23 to "r = 0.08 [−0.02, 0.17], n = 417 full window".

### D2 — Rounding inconsistency for the ex-pandemic national tmax CI (minor)

- The same value (CSV CI low = −0.015) is rendered **[−0.01, 0.18]** in
  README lines 27 and 112, insights headline line 7, the decision chart
  and the dashboard KPI, but **[−0.02, 0.18]** in insights Finding 1
  line 24. Both are defensible roundings of −0.015, but the deliverable
  should use one. Fix: pick the majority rendering [−0.01, 0.18] and use
  it in insights line 24 too (or state the 3-dp value once). Cosmetic;
  does not change any conclusion.

## Notes (not defects)

- N1: Plan §8/§3.6 say the national pair is "406 months"; the delivered
  pair is **417 months** (1992-02 – 2026-10, MoM %). 406 is the YoY window
  (1993-01 – 2026-10). The README documents this distinction explicitly
  ("The brief's '406 months' … is the YoY window"). Plan arithmetic, not a
  deliverable error.
- N2: README says "Total committed data: ~230 KB"; measured 241,661 bytes
  (≈242 KB). Trivial approximation with "~"; no action needed.
- N3: Chart 04's weather line has no legend entry (right axis label
  "Weather (°F)" identifies it). Cosmetic.
- N4: Chart 02 x-axis label reads "Weather variable (°F or inches)" on all
  four panels (tmax panels are °F, pcpn panels inches). Cosmetic.
- N5: My screenshot is not byte-identical to the coder's (1,222,237 vs
  1,222,223 bytes, different md5) — a live render; content verified
  identical by visual inspection. Not a defect.

## Plan §8 success checklist (tester verification)

- [x] Problem + audience (README) — yes
- [x] Provenance documented (data/README.md) — yes
- [x] Exactly 5 labelled charts — yes, all legible
- [x] 3 findings + 1 recommendation (insights_summary.md) — yes (4 findings + recommendation), subject to D1/D2
- [x] README: setup, sample outputs, limitations, "association, not causation", MSRS caveat, pandemic note, no-pooling note — yes
- [x] No credentials; committed data < 1 MB — yes (241,661 bytes)
- [x] One metric manually validated and recorded — yes (§6 above)
- [x] Pipeline runs end-to-end (`--offline` from committed data) — yes, byte-identical
- [x] Notebook runs top-to-bottom without errors — yes, 18 cells, 0 errors
- [x] Weather-sales impact notebook delivered — yes
- [x] Decision chart delivered (two panels, signal bar, null wording) — yes
- [x] National pair delivered (417 months MoM; plan's "406" is the YoY window, see N1) — yes
- [x] California pair delivered (92 months) with subsector contrast (445 + 448) — yes
- [x] Lag + placebo analysis delivered — yes
- [x] Extreme-month case table delivered — yes (60 rows)
- [x] Seasonal-naive baseline, labelled "naive benchmark, not a model" — yes
- [x] Pandemic handling delivered — yes
- [x] No-pooling rule honoured — yes (verified in CSVs, charts, docs)
- [x] Coverage ≥ 30 — yes, 66.67%
- [x] Streamlit smoke on fresh port 8503 with real screenshot — yes
- [x] Orchestrator validate 11/11 — yes

## Files changed by the tester

- `test_report.md` (this file) and `checkpoint-stage4-tester.md` only.
  No code, data, chart, notebook or doc was edited. The tester's run
  scripts live in `~/workspace/` (`day33-tester-handval.py`,
  `day33-tester-screenshot.py`, `day33-tester-nb2-out.ipynb`,
  `day33-nb-err.py`, `day33-nb-check.py`, `day33-streamlit-8503.log`) —
  outside the day folder, as required. `screenshots/dashboard.png` was
  re-captured by the mandatory smoke gate (port 8503).
