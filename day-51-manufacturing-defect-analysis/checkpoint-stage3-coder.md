# Checkpoint — Stage 3 Coder, Day 51 Manufacturing Defect Analysis

## What was produced

Full project per `plan.md` §3/§6 (original code, Day 50 structure
mirrored): `src/{__init__,features,metrics,model,data_pipeline,
make_charts,app}.py` + `src/requirements.txt`, `tests/` (conftest +
7 test files), `notebooks/analysis.ipynb` (executed, 0 errors, root
resolved from notebook location), exactly 15 processed CSVs in
`data/processed/`, exactly 5 charts in `outputs/charts/`,
`outputs/insights_summary.md`, `README.md`, `data/README.md`,
`data/data_source.json`, `docs/methods_and_caveats.md`, `LICENSE`
(MIT, as Day 50), `pyproject.toml`, `requirements.txt` (Day 50 pins
verbatim), `.gitignore` (does not exclude `data/`; only
`data/raw/*_synthetic.json`), `.pre-commit-config.yaml`,
`screenshots/dashboard.png` (real capture), `.venv/` with pinned
deps + dev tools (black/ruff/mypy from root `requirements-dev.txt`;
playwright 1.66.1 installed in venv for the screenshot only, not in
requirements).

Data: UCI Steel Plates Faults 198 downloaded live 2026-12-28 from
`https://archive.ics.uci.edu/static/public/198/steel+plates+faults.zip`
(100,890 B, SHA-256 `cb8eb985…3919`). Raw committed verbatim:
`Faults.NNA` 299,482 B SHA-256 `08994f5b…fb55` (matches the brief's
secondary-source cross-check exactly), `Faults27x7_var` 497 B
`887dbfa1…a953`. Asserts pass: 1,941 × 34, 27 features + 7
indicators, indicators ∈ {0,1}, every row sum = 1, A300+A400 = 1,
0 missing/duplicates/constants. Leakage guard test passes (7
indicators + label in no feature set).

## Verified numbers (all from committed CSVs)

- Pareto (share among recorded faults): Other_Faults 673 (34.67%),
  Bumps 402 (20.71%), K_Scatch 391 (20.14%), Z_Scratch 190 (9.79%),
  Pastry 158 (8.14%), Stains 72 (3.71%), Dirtiness 55 (2.83%);
  top-2 55.38%, top-3 75.53%, Bumps+K_Scatch 40.86%.
- Associations: steel type × fault Cramér's V 0.586 (BH p < 1e-6);
  A300 mix Bumps 35.91%/Z_Scratch 22.14%/K_Scatch 0.13%, A400 mix
  K_Scatch 33.51%/Bumps 10.57%/Z_Scratch 1.55%. Thickness KW
  epsilon² 0.334, conveyor epsilon² 0.203 (BH p < 1e-6).
  Confounding: median thickness A300 70 vs A400 40; ≤50 band 0.64%
  vs 70.45%.
- Split 1,164/388/389 stratified seed 42. Baselines test macro-F1:
  majority 0.074, stratified 0.126. CV (train only, all-27): LR
  0.664 ± 0.008, RF 0.790 ± 0.012, HGB 0.808 ± 0.035 → winner HGB.
  Test macro-F1 **0.787**, bootstrap 95% CI [0.728, 0.831], balanced
  accuracy 0.780, accuracy 0.784, macro PR-AUC 0.862, log loss 1.022
  (RF test macro-F1 0.797, log loss 0.695 — winner overconfident).
- Per-class test F1 (support): K_Scatch 0.954 (78), Z_Scratch 0.919
  (38), Stains 0.857 (14), Other_Faults 0.755 (135), Dirtiness 0.727
  (11), Bumps 0.658 (81), Pastry 0.635 (32). Top confusion
  Bumps→Other_Faults 24/81.
- Ablations (HGB): raw-14 CV 0.790 / val 0.821 / test 0.808;
  all-27 0.808 / 0.791 / 0.787; no-position-23 0.792 / 0.776 /
  0.771 (−0.016). Derived indexes do not clearly earn their keep.
- Grouped permutation (validation): process context 0.269, derived
  0.226, geometry/position 0.150, luminosity 0.063.
- Anomaly (descriptive): IF flags 12/389 test (3.1%), Mahalanobis
  12/389, overlap 6, Jaccard 0.333; flagged error rate 41.7% (5/12)
  vs 21.0% unflagged. No anomaly precision/recall anywhere.
- Hand-validated: top-3 Pareto (673+402+391)/1941 = 75.528078%
  = CSV; Bumps F1 from confusion TP50/FP21/FN31: P 0.704225,
  R 0.617284, F1 0.657895 = CSV exactly.

## Gates

- `black --check src tests` clean; `ruff check src tests` clean;
  `mypy src tests` (from inside day folder) clean, 15 files.
- `pytest tests/ -q --cov=src`: **27 passed, coverage 86.75%**
  (app.py 25.58% — exercised by smoke, expected; rest ≥88%).
  Includes `test_offline.py`: offline rebuild from committed raw
  byte-identical (hash compare) — verified.
- Notebook executed end-to-end, 0 errors (18 cells).
- Streamlit smoke: port 8503 (8502 also used, then freed), HTTP 200
  on `/` and `/_stcore/health` ("ok"), clean log, real full-page
  screenshot `screenshots/dashboard.png` 84,441 B, 1400×1100
  (Playwright chromium headless shell via explicit executable_path —
  the venv playwright 1.66.1 default browser build 1260 is not in
  the local cache; cached 1248 shell used). Server killed, ports
  8502/8503 verified free.
- All 5 charts visually checked (legible, bars from zero, counts
  labelled, caveats on-chart; Pareto label overlap fixed).
- Pipeline runtime ~5m48s offline (HGB 300 iters × 18 fits is the
  bottleneck, plan-specified config); full pytest+coverage 8m25s
  because test_offline reruns it. Tester: budget ~9 minutes, this
  is not a hang.

## Known gaps / notes for tester

- P-values < 5e-7 print as 0.000000 in CSVs (6 dp); docs report
  p < 0.000001. Dummy log losses ≈23.5/28.0 are epsilon-clipping
  artefacts of one-hot dummy probabilities, explained in methods.
- `process_context` grouped permutation covers 4 columns / 3
  variables (steel type is an A300/A400 one-hot pair) — documented.
- Mahalanobis uses robust-scaled raw-14 (scaling documented in
  methods) so Y-coordinate scale does not dominate covariance.
- No GitHub push (publisher stage). Orchestrator validate not run
  by coder (it re-runs pytest; tester/optimizer gate).

## Next role's first step

Tester: use the existing `.venv` (do not reinstall), re-run
black/ruff/mypy + `pytest --cov=src` (allow ~9 min), Streamlit
smoke on a fresh port ≥8502 with screenshot check, hand-validate
one metric from the CSVs, chart legibility, then `test_report.md`.
