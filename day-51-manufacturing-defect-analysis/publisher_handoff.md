# Publisher handoff — Day 51 (2026-12-28, STAGING ONLY)

Repo `vinodvicki/60-day-data-ai-portfolio`, branch `main`. NOT pushed
by Stage 6; parent uploads via browser route, one commit per numbered
group in order, binaries first, repo-relative paths preserved. Staged
at `~/workspace/day-51-push/` (13 group dirs + `PUSH_PLAN.md`,
`browser-upload-list.txt`, `push-state.json`, `manifest.json`,
root-new README+CHANGELOG copies, `upload/` copies); staging dir
itself is NOT uploaded. Groups 03–04 replace existing root files;
all others new. Expected live head (verified read-only via GitHub
connector `list_commits`, Day 50 tests commit):
`abbad9a763055345386ae76938ff26f0c0159f2a`. Parent must re-confirm
live head and diff root README/CHANGELOG vs live before uploading,
then verify the live Day 51 page renders + CI. Do not claim live
until verified. **Total: 13 groups, 61 files (59 day files + root
README + CHANGELOG)**; exact bytes in `PUSH_PLAN.md`/`manifest.json`.
Every file <1 MB (largest: `data/raw/Faults.NNA`, 299,482 B).
Dotfiles `.gitignore` + `.pre-commit-config.yaml` are in group 08 —
include them. Group 06 has 2 raw files (`Faults.NNA` +
`Faults27x7_var`, committed verbatim).

## Frozen-tree check (PASS)

All README/insights/methods/data-README-referenced paths exist on
disk (script-checked, 0 missing): screenshot (84,443 B), 5 charts
(chart 02 = 151,243 B with per-segment counts), 2 raw files, 15
processed CSVs, docs, insights, notebook (18 cells, 0 errors),
LICENSE, src files, requirements. Tree matches plan §3 exactly
(58 files + this handoff = 59 day files). No `.venv/`, caches,
`.coverage`, `__pycache__` in upload set; `.gitignore` excludes only
`data/raw/*_synthetic.json` from data; both `requirements.txt`
copies identical, 12 deps pinned `==`; committed `data/` =
435,303 B (<5 MB), largest data file 299,482 B (<1 MB).

## Gates

- pytest **27 passed, coverage 86.90%** (optimizer re-run after the
  chart-02 label fix; 687 stmts, 90 missed). Stage-3/4 records show
  86.75% — true for their runs, superseded by 86.90% in README.
- black/ruff/mypy clean (15 files); offline rebuild byte-identical
  (15 processed CSVs + 5 charts hash-verified by tester; charts
  01/03/04/05 byte-identical after optimizer regeneration);
  Streamlit smoke port 8504, HTTP 200 `/` + `/_stcore/health`,
  screenshot 84,443 B (1400×1100) inspected, server killed, port
  verified free; hand-validated Pareto top-3 75.528078%, Bumps F1
  0.657895 from confusion matrix, anomaly overlap/Jaccard,
  abstention curve.
- Leakage guard test passes: none of the 7 fault indicators or the
  label enters any feature matrix (all_27 / raw_14 / no_position_23).

## Final numbers

Steel Plates Faults (UCI 198, Buscema, Terzi & Tastle 2010,
DOI 10.24432/C5J88N, CC BY 4.0, downloaded 2026-12-28; raw
`Faults.NNA` 299,482 B + `Faults27x7_var` 497 B committed verbatim,
`synthetic: false`). 1,941 recorded faults, 7 types: Other_Faults
673 (34.67%, heterogeneous catch-all, largest class), Bumps 402
(20.71%), K_Scatch 391 (20.14%), Z_Scratch 190, Pastry 158,
Stains 72, Dirtiness 55; top-3 = 75.53% of recorded faults, largest
named Bumps + K_Scatch = 40.86%. Fault mix by steel type Cramér's
V = 0.586 (A300 n=777: Bumps 35.91%, K_Scatch 0.13% = 1; A400
n=1,164: K_Scatch 33.51%, Bumps 10.57%); steel type and thickness
confounded (median 70 vs 40). Thickness/conveyor epsilon² 0.334 /
0.203. Histogram gradient boosting (CV-selected on train only, CV
macro-F1 0.808 ± 0.035) test macro-F1 **0.786520**, bootstrap 95%
CI [0.727921, 0.830768], balanced accuracy 0.780, macro PR-AUC
0.862, vs majority dummy 0.074; weakest Bumps F1 0.658 / Pastry
0.635, dominant confusion Bumps ↔ Other_Faults; raw-14 ablation
test 0.808 (derived indexes do not clearly earn their keep);
winner probabilities overconfident (log loss 1.022 vs RF 0.695).
Anomaly review queue descriptive only: IsolationForest flags
12/389, Mahalanobis 12, overlap 6 (Jaccard 0.333), flagged error
41.7% vs 21.0% unflagged, no ground truth.

Caveats, front and centre everywhere: **faults only** — no
defect-free plates, no production denominator, shares are among
recorded faults, never defect/yield/quality rates; **no
timestamps**/plate/shift/machine IDs — no time-series or control
chart, row order is never time; `Other_Faults` catch-all is the
largest class, first action is split/characterise it; features
measure the fault itself at inspection (only steel type, thickness,
conveyor length are upstream process context) — classifier =
inspection-signature triage, no causal claims; one undocumented
2010 source, derived-index formulas undocumented; CSV p-values
<5×10⁻⁷ print `0.000000` at 6 dp (documented, reported p <
0.000001); not a production QC system.
