# Day 38 — Checkpoint Stage 3: Coder

**Date:** 2026-12-15. **Role:** coder only. Built exactly plan §5;
no GitHub push/write, no endpoint re-search (brief URL verbatim).

## 1. What was produced (day folder `day-38-property-price-estimation-model/`)

51 of the 56 planned files (the other 5 — `test_report.md`,
`publisher_handoff.md`, checkpoints 4–6 — belong to later roles and
were not fabricated). No extra/clutter files; caches removed after
final validate.

- Config: `pyproject.toml`, `requirements.txt`, `src/requirements.txt`
  (Day 37 pins + scikit-learn==1.9.1 + scipy==1.18.1 verbatim, headers
  say Day 38), `.gitignore` (exact-path
  `data/raw/ames_housing_source.txt` + synthetic pattern; does NOT
  exclude `data/`), `.pre-commit-config.yaml`, `LICENSE`. `.venv/`
  created (Python 3.12.3; pandas 3.1.1, numpy 2.5.5, matplotlib
  3.11.2, plotly 7.1.0, streamlit 1.67.0, requests 2.34.2, pytest
  9.2.0, pytest-cov 7.1.0, jupyter 1.1.1, nbformat 5.11.1,
  scikit-learn 1.9.1, scipy 1.18.1; dev black 26.10.1, ruff 0.17.4,
  mypy 2.4.1; playwright 1.66.0 in venv only as smoke tool, NOT in
  requirements.txt). No new dependency.
- `src/__init__.py`, `src/features.py` (schema lists, leakage
  deny-list, cleaning, derived features, preprocessor),
  `src/diagnostics.py` (metrics, band/subgroup/predicted-band tables,
  permutation importance), `src/model.py` (frozen specs, baselines,
  OOF, winner rule, sensitivities, what-if clamping),
  `src/data_pipeline.py` (live fetch + anchor/hash asserts + slim
  extract + source deletion + `data_source.json`; offline
  byte-identical), `src/sql_queries.py` (Q1–Q6 + pandas twins),
  `src/make_charts.py` (5 PNGs), `src/app.py` (Streamlit 5 tabs,
  caveat banner every tab, 10-input clamped what-if).
- Data: `data/raw/ames_housing_slim.txt` (**915,024 B**, SHA-256
  `ace6d264…5959b`, 2,930 × 80, Order/PID dropped, values otherwise
  verbatim); `data/data_source.json` (source 960,807 B, SHA-256
  `6cfe6cb5…cfcc`, slim bytes/hash, `synthetic: false`); 10 processed
  CSVs per plan schemas (model comparison 6, error-by-band 30, OOF
  2,925, permutation 76, sensitivity 12, subgroup 11, predicted-band
  5, cleaning audit 10, excluded outliers 5, feature dictionary 80).
  Committed `data/` = 1,380,224 B, every file < 1 MB. The source
  download was git-ignored by exact path AND deleted after slimming.
- `outputs/charts/01…05_*.png` (all viewed, legible, units + source
  notes + caveat captions; $-escaping and label-stagger fixes applied
  after first render), `outputs/insights_summary.md` (3 findings +
  1 recommendation), `README.md` (caveat above first chart, headline
  placeholders filled), `data/README.md` (provenance + hand
  validation), `docs/methods_and_caveats.md`,
  `notebooks/analysis.ipynb` (25 cells, executed, 0 error cells,
  `_find_root()`; chart images referenced by relative link, not
  embedded, to stay under the 1 MB file cap — 67,884 B),
  `screenshots/dashboard.png` (real capture).

## 2. Verified numbers / gates (from inside the day folder unless stated)

- **Live pipeline** `python src/data_pipeline.py` exit 0 in 3m04s
  (plan runtime target < 5 min). Anchors asserted exactly: source
  960,807 B + SHA-256, 2,930 × 82, SalePrice median $160,000 / min
  $12,789 / max $755,000, 5 rows `Gr Liv Area > 4000` → primary
  n = 2,925, full-sample bands 237/1,016/801/638/238 (primary
  237/1,016/798/638/236), 28 neighbourhoods, `Lot Frontage` 490 NA.
  76 model features asserted (74 raw − 2 replaced years + 4 derived).
- **Headlines** (from committed CSVs, filled everywhere consistently):
  winner **Ridge (log1p)** MAE **$13,044.34**, RMSE $19,455.32, MAPE
  7.996891%, median APE 5.363232%, bias −$613.14, within ±10%
  75.384615%, within ±20% 93.504274%, R² 0.938641, RMSLE 0.117057;
  median baseline MAE $55,737.44, $/sq-ft baseline $38,429.73,
  RandomForest $15,663.23, HistGB log $13,686.53, HistGB raw
  comparator $13,706.86. Winner error by band: <$100k (n=237) MAE
  $12,858.18, median APE 10.346629%, bias +$8,688.31; $100k–<$150k
  (1,016) $9,148.85 / 5.229708% / +$120.12; $150k–<$200k (798)
  $11,184.95 / 4.807864% / +$676.90; $200k–<$300k (638) $16,097.84 /
  5.046411% / −$2,949.69; ≥$300k (236) $28,034.15 / 5.407110% /
  −$11,156.25. Sensitivities (winner): temporal 2010 MAE $14,491.79
  (n_eval 341), neighbourhood GroupKFold $14,735.93, Normal-only
  refit $11,187.17 (n=2,412), include-outliers $14,925.18 (RMSE
  $37,019.71). Permutation top-3: overall_qual +$7,088.23,
  gr_liv_area +$5,227.50, house_age_2010 +$4,829.13. What-if at
  median/mode defaults: $159,770, predicted band $150k–<$200k, ratio
  interval $144,019–$173,930.
- **Offline** `--offline` CLI rebuild (2m50s) byte-identical:
  sha256 of all 10 processed CSVs unchanged, `data_source.json` hash
  unchanged (also `tests/test_offline.py` in a tmp copy).
- **Lint/type:** `black --check src tests` clean; `ruff check src
  tests` clean; `python -m mypy src tests` clean (17 files).
- **Tests:** `pytest tests/ -q --cov=src --cov-fail-under=30` →
  **32 passed, coverage 91.31%** (ONE figure, quoted in README;
  app.py 99% via Streamlit AppTest + smoke, diagnostics/sql 100%,
  data_pipeline 66% — live-download path is the uncovered share).
  SQL Q1–Q6 parity vs pandas twins (counts exact, money tol 1e-6)
  in `tests/test_sql.py`. Note pytest takes ~4 min because the
  offline test reruns the full modelling pipeline (RandomForest OOF
  is the long pole); validate re-runs pytest, so budget ~4 min.
- **Notebook:** `nbconvert --execute` exit 0, 0 error cells.
- **Streamlit smoke:** fresh port **8518**, HTTP 200 on `/` and
  `/_stcore/health` ("ok"), real screenshot captured and viewed
  (KPIs Ridge (log) / $13,044 / 5.4% / 93.5% / 2,925, caveat banner
  + scatter visible), **170,745 B, md5
  518efb070f77d79638002f1fe4382519**, server killed, port 8518
  verified free. Playwright 1.66.0's default chromium build (1259)
  is not in the local cache; screenshot used cached
  `chromium_headless_shell-1248` via `executable_path`. Server log
  showed the known sandbox inotify watch-limit OSError after render;
  app rendered correctly throughout.
- **Hand validation** (independent stdlib-`csv` recomputation from
  `oof_predictions.csv`; recorded in `data/README.md`): winner
  <$100k MAE $12,858.180717 vs CSV $12,858.18, diff +$0.000717;
  median APE 10.346625% vs 10.346629%, diff −0.000004 pp;
  median-baseline overall MAE $55,737.435214 vs $55,737.44, diff
  −$0.004786 — all diffs are cent-rounding of committed OOF
  predictions.
- **Orchestrator:** `python agents/orchestrator.py --day 38 validate`
  from portfolio root → **11/11 checks passed** (source download
  absent, caches cleaned before the run; validate's pytest: 32 passed
  in 169.42s).

## 3. Known gaps / defects

- Licence is "freely available with attribution", not an explicit
  open licence — inherited residual risk, mitigated per plan §3
  (attribution, no CC claim, PID dropped, documentation not
  committed).
- Pipeline/pytest runtime ~3–4 min per full run (frozen RandomForest
  spec on this VM); within the plan's < 5 min target but tester and
  CI should budget for it. No spec was changed to speed it up.
- Notebook chart images are relative markdown links, not embedded
  outputs (embedding pushed the notebook to 1,018,259 B, over the
  1 MB cap); they render in Jupyter/GitHub from `outputs/charts/`.
- No root README/CHANGELOG/GitHub touched (optimizer/publisher).
- Playwright browser-build cache mismatch noted above (tester: use
  `executable_path` to the 1248 headless shell, or install).

## 4. Tester's first step

Use the existing `.venv` (do not reinstall): re-run
`pytest tests/ -q --cov=src --cov-report=term-missing --cov-fail-under=30`
(expect 32 passed, coverage 91.31%, ~4 min), then the mandatory
Streamlit smoke gate on a fresh port ≥ 8502 (not 8518 unless free)
with a real screenshot, kill + port-free check, one band metric
hand-validated from `oof_predictions.csv`, and chart legibility —
before writing `test_report.md`.

## Optimizer addendum (2026-12-15, Stage 5)

Final figures supersede the stage figures above: coverage **91.34%**
(32 passed; README updated), screenshot **168,256 B, md5
`c4af1b119e94f359561ede2333607a2e`** (fresh port 8527 recapture after
the D2 app fix). Historical numbers above are unchanged. Detail:
`checkpoint-stage5-optimizer.md`.
