# Checkpoint — Stage 4 Tester (Day 27)

- **Stage:** 4 — Tester
- **Day / project:** Day 27 — Education Inequality Dashboard (`day-27-education-inequality-dashboard`)
- **Date:** 2026-12-04 (America/Los_Angeles)

## Files changed

- `test_report.md` — full independent verification report.
- `screenshots/dashboard.png` — re-captured by the tester on port 8503
  (744,870 bytes, md5 `f34ecc92fffcdf37c4e659d8edcc744c` — byte-identical to
  the coder's capture).
- No code, data, or other files edited.

## Gate result: PASS with 1 minor defect + 3 minor plan deviations

- `py_compile` OK; pytest **49 passed, coverage 71.43%** (threshold 30),
  both from inside the day folder and from the repo root.
- black clean, ruff clean, mypy clean (strict-by-default, from the day folder).
- Notebook: 20 cells, 0 errors, also from a copy without `data/raw/`.
- Orchestrator `validate`: **11/11**.
- Offline rebuild: byte-identical for every processed file; `data_source.json`
  not clobbered.
- Streamlit smoke on **port 8503**: HTTP 200 on `/` and `/_stcore/health`,
  real full-page screenshot (1280×4558), server killed, port free.
- Hand validation: TX cohort-weighted graduation rate **91.0382%**,
  diff 0.00001 pp vs `summaries.csv`. Econ gap mean 4.2992 pp (n=7,082),
  race gap mean 8.4694 pp (n=4,171), LR full AUC 0.705648, fairness parity
  0.9671 / EO 0.9617 recomputed — all match the committed CSVs.
- Charts: all 4 viewed, legible; confusion matrices match
  `classifier_metrics.csv`.

## Defects found

1. **Minor — wrong published number:** `outputs/insights_summary.md:39`
   says the High–Low poverty-band gap has n = 6,411; the correct n is
   **6,408** (`inference.csv`, panel band counts 3,596 + 2,812, and the
   notebook stored output all agree). Likely stale from before the SAIPE
   band patch (3 rows flipped Low→Medium). Fix: 6,411 → 6,408.
2. **Minor plan deviations (chart annotations, numbers correct):**
   - Chart 01 annotates pooled r (−0.17), plan §6.1 says demeaned r
     (`src/make_charts.py:107`).
   - Chart 02 shows the Q5–Q1 gap but no 95% CI, plan §6.2 says CI
     annotated (`src/make_charts.py:147–154`).
   - Chart 03 panel (b) legend has no band n, plan §6.3 says each line
     labelled with its n.
3. **Observations (not defects):** Streamlit log shows a watchdog inotify
   watch-limit traceback at startup (VM limit, server still served fine);
   dashboard tables scroll horizontally at 1280 px; p-values stored
   rounded to 6 dp (0.000000) in the CSVs.

## Verified coder claims (all confirmed)

Panel 10,659 / 2,364 districts / 28 state-years; reconciliation
22,225 − 3,328 − 868 − 6,431 − 939 = 10,659; WY 2015 n = 47 (D2 PASS);
pooled r −0.17, demeaned r −0.109; OLS −0.144 pp/$1,000 (CI −0.238 to
−0.051, p = 0.0025, R² = 0.41); Q5–Q1 −4.6 pp; Low 93.5% vs High 84.3%;
econ gap +4.3 pp, race gap +8.5 pp; classifier test 2019 n = 1,369,
LR full 0.706 / funding-only 0.529, tree full 0.726 / funding-only 0.546;
fairness LR full parity 0.967, EO 0.962. All disclosed in-stage defects
verified as handled as claimed. Day 26 untouched; Day 25 fix not bundled.

## Next role's first step (Optimizer)

Fix defect 1 (`outputs/insights_summary.md:39`, 6,411 → 6,408), then decide
whether to align the three chart annotations with plan §6 (D2–D4) or record
them as accepted deviations. Re-run pytest + mypy after any change.
