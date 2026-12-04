# Test Report — Day 27 Education Inequality Dashboard

**Tester:** Stage 4 (independent re-verification; no code edited)
**Date:** 2026-12-04 (America/Los_Angeles)
**Day folder:** `day-27-education-inequality-dashboard/`
**Venv:** the coder's `.venv` (Python 3.12.3, streamlit 1.67.0) — used as-is, nothing installed.

## Verdict: PASS with 1 minor defect + 3 minor plan deviations

All gates pass. One published number is wrong (insights_summary.md n = 6,411
vs 6,408 everywhere else) and three chart annotations deviate from the plan's
§6 wording (numbers themselves are correct). Nothing blocks the day; the
optimizer should fix the one wrong number.

## Gate results (all re-run independently)

| Gate | Result |
|---|---|
| `py_compile` all `src/*.py` + `tests/*.py` | OK |
| pytest, from inside the day folder: `pytest tests/ -q --cov=src --cov-fail-under=30` | **49 passed, 1 warning, coverage 71.43%** (threshold 30) |
| pytest, from the repo root (day venv): `pytest day-27-education-inequality-dashboard/tests/ -q --cov=... --cov-fail-under=30` | **49 passed, 1 warning, coverage 71.43%** |
| `black --check src tests` | Clean — 16 files unchanged |
| `ruff check src tests` | Clean — all checks passed |
| `mypy src tests` (from inside the day folder) | Clean — "Success: no issues found in 16 source files" |
| Notebook `nbconvert --execute` (day folder) | Exit 0, **20 cells, 0 error cells** |
| Notebook from a copy without `data/raw/` | Exit 0, **20 cells, 0 error cells** |
| Orchestrator `validate --day 27` (from inside the day folder) | **11/11** |
| Pipeline `--offline` rebuild | Exit 0, "Offline rebuild complete: 10659 district-years"; **every** processed file byte-identical afterwards (all 12 panel/small CSVs, SQLite, and `data_source.json` md5 unchanged — stronger than the tolerance rule requires) |
| Streamlit smoke, **port 8503** (fresh; coder used 8502) | HTTP **200** on `/` and on `/_stcore/health`; screenshot `screenshots/dashboard.png`, **744,870 bytes, md5 f34ecc92fffcdf37c4e659d8edcc744c** — byte-identical to the coder's capture; server killed, **port 8503 verified free** |

The one pytest warning is a `ConstantInputWarning` in
`tests/test_stats.py::test_demeaned_r_removes_group_means`
(`src/stats.py:108`, constant input to `pearsonr` on a toy frame) — harmless.

## Panel / reconciliation (recomputed from `data_source.json` per-state-year counts)

- Panel **10,659 district-years, 2,364 districts, 28 state-years** — CA 2,028;
  TX 3,830; NY 3,154; FL 335; MA 1,124; WY 188. District counts re-derived
  from the panel CSVs: CA 424, TX 968, NY 633, FL 67, MA 225, WY 47 (= 2,364).
- Reconciliation verified: 22,225 finance rows − 3,328 sentinel − 868
  enrolment <100 − 6,431 no grad match − 939 no SAIPE match = **10,659**.
- Smallest state-year n = **47** (WY 2015/2017/2018/2019) — rule D2 ≥ 30 PASS.
- TX has 4 state-years (no 2019), WY has 4 (no 2016); all others 5 → 28.
- `data_source.json` records `synthetic: false`, TX-2019/WY-2016 0 grad rows,
  and the absence is documented in README, `data/README.md`,
  `outputs/insights_summary.md`, the notebook, and chart 03's footnote.
  Tests assert 28 state-years (`tests/test_pipeline.py:160–166, 192`).
- Day 26 CI-flake rules confirmed present in `tests/test_pipeline.py`:
  SQLite compared by content (`_sqlite_content`, schema + row count +
  per-column value multiset), model CSVs by micro-unit tolerance (diff ≤ 1),
  version-stamp regression test stamps a **different** version than the
  committed file's own and asserts the comparison still passes, plus a
  genuine-change rejection test (changed value / dropped row must raise).

## Hand-validation (independent script, plain `csv` only, no `src` imports)

Script: `~/workspace/day27_tester/hand_validate.py`

- **TX state cohort-weighted graduation rate: 91.0382%** (3,830 rows, cohort
  1,386,886) vs `summaries.csv` 91.0382% → **diff 0.00001 pp**. Matches the
  coder's suggested metric exactly.
- Mean econ gap **4.2992 pp (n = 7,082)** → published 4.3 pp ✓
- Mean race gap **8.4694 pp (n = 4,171)** → published 8.5 pp ✓
- Classifier spot-checks from `classifier_metrics.csv`: LR full AUC
  **0.705648** → 0.706 ✓; LR funding-only 0.529361 → 0.529 ✓; tree full
  0.726226 → 0.726 ✓; tree funding-only 0.546142 → 0.546 ✓; LR full
  n_test 1,369, tn/fp/fn/tp 278/342/153/596 ✓ (matches chart 04).
- Fairness recomputed from `fairness.csv`: LR full parity diff **0.9671**
  (csv 0.967088) ✓; EO diff **0.9617** (csv 0.961694) ✓; bands Low 554 /
  Medium 575 / High 240, predicted-positive Low 98.4% vs High 1.7% ✓.

## Other published numbers spot-checked against the committed CSVs

- `inference.csv`: pooled r −0.171719 → −0.17 ✓; demeaned r −0.108688 →
  −0.109 ✓; OLS funding coef −0.144307, 95% CI −0.237894 to −0.050719,
  p = 0.002510, R² = 0.4076 ✓; Q5–Q1 district-mean −3.305032, CI −3.845 to
  −2.765, n = 4,267 ✓; High–Low −6.312190, CI −6.688 to −5.936, **n = 6,408**
  (see defect 1); econ gap 4.299209, race gap 8.469432 ✓.
- Cohort-weighted Q5–Q1 gap: 86.4268% − 91.0290% = **−4.6022 pp** → −4.6 pp ✓.
- Low 93.5330% vs High 84.2996% → 93.5% vs 84.3% ✓ (gap 9.2 pp ✓).
- `ols_results.csv`: **13 data rows** (const + 5 state dummies + 4 year
  dummies + 3 slopes = 13) — the plan's stated 16 is wrong; its own term
  list sums to 13. Coder's disclosure is correct.
- `summaries.csv`: 47 rows = 6 state + 28 state_year + 5 year +
  3 poverty_band + 5 funding_quintile ✓.
- Insights classifier table (all 4 rows) and fairness table (all 6 rows)
  match `classifier_metrics.csv` / `fairness.csv` to the printed precision ✓.
- Findings: NY $23,425.67 mean / 86.85% ✓; TX $10,534.71 / 91.0382% ✓.
- SAIPE scaling: panel `poverty_rate_pct` range 1.47–60.83 (percent scale);
  0 band mismatches against the stored rate; boundary rows behave per spec
  (9.99 → Low, 10.00 → Medium, 20.00 → Medium). `data/README.md` documents
  the raw proportion semantics (observed 0.01–0.61, e.g. WY 2016: 0.112583)
  and the ×100 conversion.
- D4 pooling: WY High n = 13, FL Low n = 5 — verified from the panels and
  documented in `data/README.md:88–90`.
- App KPIs in the screenshot: 10,659 district-years, 2,364 districts,
  median funding $13,386 (recomputed median from panels: 13,386.0 ✓),
  median graduation 92.0% (recomputed 92.0 ✓), mean econ gap 4.3 pp ✓.
- README Visuals embeds all 4 charts + the dashboard preview (lines
  108–131); all referenced files exist. `.gitignore` does NOT exclude
  `data/` (only `data/raw/panel_synthetic.csv`). No file > 1 MB;
  `data/` total 2.3 MB.

## Chart legibility (all 4 PNGs viewed)

- **01_funding_vs_graduation.png** — legible; axes labelled with units;
  legend with band n (Low 2,812 / Medium 4,251 / High 3,596); footnote uses
  "USD" wording (mathtext fix verified). See deviation D2.
- **02_quintile_gap.png** — legible; Q1 91.0% → Q5 86.4%, gap −4.6 pp,
  n and cohort per quintile. See deviation D3.
- **03_poverty_trends.png** — legible; both panels readable; TX-2019
  footnote present. See deviation D4.
- **04_classifier.png** — legible; confusion matrices match
  `classifier_metrics.csv` (LR 278/342/153/596; tree 420/200/238/511);
  ROC AUCs 0.73 / 0.55 / 0.71 / 0.53 match the CSVs.
- Dashboard screenshot viewed: full app renders with no error — header,
  KPIs, funding, equity gaps, trends, classifier + fairness, methodology
  and limitations, attribution footer all present.

## Defects found

### Defect 1 (minor — wrong published number): insights_summary.md n = 6,411

- **File/line:** `outputs/insights_summary.md:39` — "High–Low poverty-band
  gap: district-mean difference −6.3 pp (95% CI −6.7 to −5.9, **n = 6,411**)."
- **Correct value: n = 6,408.** Three independent sources agree:
  `data/processed/inference.csv:6` (`ttest_high_minus_low_poverty`, n = 6408);
  panel band counts High 3,596 + Low 2,812 = 6,408; notebook stored output
  (`notebooks/analysis.ipynb:385`) shows 6408.
- **Likely cause:** stale value from before the SAIPE band patch — 3 rows
  flipped Low→Medium, so the pre-patch Low count was 2,815 and the total
  6,411. The brief was apparently not regenerated after the patch.
- **Fix:** change `n = 6,411` → `n = 6,408` in `outputs/insights_summary.md`.
  No other number in the brief is stale (Q5–Q1 n = 4,267, econ n = 7,082,
  race n = 4,171, classifier and fairness tables all match the CSVs).

### Deviation D2 (minor — chart annotation vs plan §6.1): chart 01 shows pooled r, not demeaned r

- Plan §6 item 1: "the demeaned Pearson r and n annotated". Chart 01's
  subtitle reads "Pooled Pearson r = -0.17 (n=10,659)" (`src/make_charts.py:107`).
  The demeaned r (−0.109) is published correctly in README, the app text
  under the chart, `inference.csv`, and the brief — only the chart itself
  annotates the pooled value. Numbers are correct; the annotation choice
  differs from the plan.

### Deviation D3 (minor — chart annotation vs plan §6.2): chart 02 lacks the Q5–Q1 95% CI

- Plan §6 item 2: "the Q5–Q1 gap with its 95% CI annotated". Chart 02's
  title gives the gap (−4.6 pp) but no CI (`src/make_charts.py:147–154`).
  The CI (−3.8 to −2.8, district-mean) is in `inference.csv` and the brief.

### Deviation D4 (minor — chart annotation vs plan §6.3): chart 03 panel (b) legend has no band n

- Plan §6 item 3: "each line labelled with its band n". Panel (a) legend
  carries n ranges (Low n=501–624/yr, Medium n=575–957/yr, High
  n=240–933/yr); panel (b) legend lists the bands with no n.

## Observations (not defects)

- **Streamlit server log shows a watchdog inotify traceback at startup**
  (`OSError: [Errno 28] inotify watch limit reached`, in
  `~/workspace/day27_tester/streamlit_8503.log`): the VM's inotify watch
  limit is exhausted, so Streamlit's file watcher cannot start. The server
  still served HTTP 200 and rendered fully — this is an environment limit,
  not app code. (The coder's 8502 run is unaffected in substance; the
  byte-identical screenshot confirms the app itself is fine.)
- **Dashboard tables scroll horizontally** at the 1280 px capture width:
  the classifier metrics table is cut off after the `fp` column and the
  fairness table after `recall_high` in the static screenshot. The tables
  are scrollable in the live app; this is standard Streamlit behaviour, not
  a rendering failure.
- **p-values are stored rounded to 6 dp** (`0.000000`) in `inference.csv`
  and `ols_results.csv`; prose correctly reports p < 0.001, but exact
  p-values are not recoverable from the CSVs.
- The `pkill` used to stop the smoke server matched its own shell command
  line and killed that shell too; the server itself was killed and port
  8503 was verified free afterwards (`ss` shows nothing on 8503, no
  streamlit process remains).

## Known gaps (disclosed by the coder — verified as handled)

1. TX 2019 / WY 2016 absent (28 state-years) — verified and documented
   everywhere it should be (see above).
2. SAIPE proportion → percent conversion — verified (range, bands, docs).
3. Plan §3 synthetic econ-gap sign contradiction — synthetic path unused
   (live data); generator follows the §3.1 definition. Not re-verified
   beyond confirming `synthetic: false` and no synthetic file in `data/raw/`.
4. `ols_results.csv` 13 rows vs plan's 16 — verified correct (term list sums
   to 13).
5. D4 pooling (WY High 13, FL Low 5) — verified and documented.
6. Fetch fragility / one $0-expenditure district-year dropped — documented
   in `data/README.md:73` and `src/data_pipeline.py:322`; not re-probed
   (plan: one verification, reused).
7. Chart 01 footnote mathtext fix — verified visually ("USD" wording).

## Files produced by this stage

- `test_report.md` (this file) and `checkpoint-stage4-tester.md` in the day
  folder.
- Run scripts kept under `~/workspace/day27_tester/` (not /tmp):
  `day27_shot.py` (screenshot, adapted from Day 24's script),
  `hand_validate.py` (independent hand-check), `streamlit_8503.log`,
  `tester_dashboard.png` (byte-identical to the coder's capture),
  `day27_tester_before.md5` / `day27_tester_after.md5` (offline-rebuild
  comparison). Day 26 and Day 25 untouched; no Day 25 fix bundled.

## Next role's first step (Optimizer)

Fix Defect 1 (`outputs/insights_summary.md:39`, 6,411 → 6,408), then decide
whether to align the three chart annotations with plan §6 (D2–D4) or record
them as accepted deviations. Re-run pytest + mypy after any change.
