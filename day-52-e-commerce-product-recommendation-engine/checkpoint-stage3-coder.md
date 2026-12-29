# Checkpoint — Stage 3 Coder (Day 52, 2026-12-29)

Build only: no GitHub push, no staging, no root README/CHANGELOG edits,
no `test_report.md` (tester). Plan.md followed as source of truth.

## Produced files

- Code: `src/__init__.py`, `src/features.py`, `src/metrics.py`,
  `src/model.py`, `src/data_pipeline.py`, `src/make_charts.py`,
  `src/app.py`, `src/requirements.txt` (identical to root
  `requirements.txt`: Day 51 pins verbatim + `openpyxl==3.1.5`).
- Tests: `tests/conftest.py`, `test_features.py`, `test_metrics.py`,
  `test_model.py`, `test_pipeline.py`, `test_offline.py`,
  `test_make_charts.py`, `test_smoke.py` (26 tests).
- Config: `pyproject.toml` (Day 51 substance), `requirements.txt`,
  `LICENSE` (MIT code), `.gitignore` (Day 51 list + `data/raw/*.zip`,
  `data/raw/*.xlsx`; `data/` and `*.csv.gz` NOT excluded),
  `.pre-commit-config.yaml`, `.venv/` with pinned deps installed
  (plus black 26.10.1 / ruff 0.17.4 / mypy 2.4.1 dev tools).
- Data: `data/README.md`, `data/data_source.json`,
  `data/raw/interactions_2009Q4..2010Q4.csv.gz` (5 files, 379,756
  rows, 1,393,124 B), `data/raw/item_description_counts_2009Q4..2010Q4.csv.gz`
  (5 files, 15,388 rows, 180,266 B), `data/processed/*.csv` exactly 13
  tables (~780 KB). Total committed `data/` 2,362,799 B; every file
  <1 MB. Workbook/zip present locally in `data/raw/` but gitignored.
- Outputs/docs: `outputs/charts/01..05_*.png` (5),
  `outputs/insights_summary.md`, `docs/methods_and_caveats.md`,
  `notebooks/analysis.ipynb` (executed, 14 cells, 0 error cells),
  `README.md` draft with exact numbers and charts embedded,
  `screenshots/.gitkeep` placeholder (tester captures dashboard.png).

## Verified numbers

- Workbook fetched with retry, SHA-256 verified: zip
  `572e36277c2390fbfde10664750731e0a86f55e33470d91919085f0408e67bfb`
  (45,622,418 B), xlsx
  `bcbe73b35f5b7babf197fb0cb983a11f5d9ff929078d4aa53d171b1f2df2e980`
  (45,622,278 B). Sheet `Year 2009-2010` only, `InvoiceDate <
  2010-12-01`; extract max date 2010-11-30 19:35 (disjoint from
  Days 10-12, disclosed in README/data README/methods/app/notebook).
- Cohort: 385,427 lines / 4,239 customers / 3,998 items / 18,192
  invoices / 379,756 basket lines. **Plan-vs-measured:** plan expected
  391,850 lines and 1,832 eligible test customers; measured 385,427
  (6,423 difference = locked exact-duplicate step; customers/items/
  invoices match plan exactly) and 1,742 eligible under the bounded
  test window. Both differences documented in README, data README and
  methods; no cohort/protocol change made to chase the expected counts.
- Validation (train <2010-08-01, window [2010-08-01, 2010-10-01),
  1,282 eligible): tuning on validation P@10 primary only, all 9
  item-item + 4 ALS configs + popularity recorded in
  `validation_tuning.csv`. Locked item-item beta=25, n_neighbours=10
  (val P@10 0.197660); locked ALS f=32, alpha=5, lambda=0.1 (val P@10
  0.198050); popularity val P@10 0.094852. Runtime ladder step 0
  (recorded in `model_meta.csv`); SVD fallback not triggered.
- Test (train <2010-10-01, window [2010-10-01, 2010-12-01), 1,742
  eligible, mean relevant basket 25.085534, median 19, repeat share
  0.304080, unseen share 0.041031), primary slice:
  - Popularity: P@5 0.094948, P@10 0.075832, R@10 0.039135,
    NDCG@10 0.092850, HitRate@10 0.481630, coverage@10 0.002607.
  - Item-item CF: P@5 0.173594, P@10 0.152985, R@10 0.087286,
    NDCG@10 0.175012, HitRate@10 0.600459, coverage@10 0.225756.
  - ALS: P@5 0.188289, P@10 0.162629, R@10 0.112333, NDCG@10 0.197128,
    HitRate@10 0.668197, coverage@10 0.225235.
- Test new-item slice (1,622 eligible) P@10: popularity 0.029038,
  item-item 0.060296, ALS 0.055179; NDCG@10 0.033861 / 0.075046 /
  0.066794; coverage@10 0.016684 / 0.210636 / 0.241137.
- Bootstrap paired 95% CIs vs popularity (1,000, seed 42): item-item
  P@10 +0.077153 [0.070149, 0.085077], NDCG@10 +0.082162 [0.074097,
  0.091579]; ALS P@10 +0.086797 [0.079964, 0.094835], NDCG@10
  +0.104278 [0.094609, 0.114778].
- Segments P@10 (1 basket n=425 / 2-3 n=535 / 4+ n=782): popularity
  0.061882 / 0.073645 / 0.084910; item-item 0.126353 / 0.156262 /
  0.165217; ALS 0.148235 / 0.164860 / 0.168926.
- Cold start: 701 cold customers of 2,443 window customers (28.69%);
  unseen relevant 1,793 instances / 139 distinct; TF-IDF catalogue
  coverage 0.999739; 0 catalogue items with empty modal description.
  CF vs TF-IDF Jaccard@10 (top-50 items): mean 0.209, median 0.111.
- Basket/popularity: median 16 distinct items/invoice, mean 20.874725,
  single-item share 0.079321; top item 85123A bought by 952/3,538
  test-train customers (0.269079); top-10 pair share 0.029334,
  top-100 0.171789.

## Gates (run inside day folder, .venv)

- `black --check src tests` clean; `ruff check src tests` clean;
  `python -m mypy src tests` clean (15 files).
- `pytest --cov=src --cov-fail-under=30`: **26 passed, coverage
  83.26%** (single figure, corrected by Stage 5 optimizer to the tester-measured value; app.py 21.05% — exercised by tester smoke,
  stated openly).
- Offline rebuild `python src/data_pipeline.py --offline`:
  byte-identical processed CSVs (md5-verified, also hash-tested in
  `test_offline.py`). No version/runtime/timestamp rows in tables.
- Runtimes: offline pipeline 48.4 s, pytest+coverage 70.5 s
  (total ~2 min, budget <8 min). Notebook executed 0 errors.
- Charts visually checked (all 5 legible, bars from zero, caveat
  subtitles; chart 04/05 label clipping found and fixed).

## Known gaps / notes for tester

- `screenshots/dashboard.png` does not exist yet (placeholder only) —
  tester smoke gate must capture it; README already references it.
- Hand-validation target per plan section 7: smallest eligible test
  customer_id is 12349; popularity row in
  `per_customer_test_metrics.csv` has relevant_count 54, hits@10 1,
  P@10 0.100000, NDCG@10 0.063621 (coder spot-check only; tester
  recomputes independently from extracts + `item_catalogue.csv`).
- Description counts are quarterly, so validation descriptions use
  quarters up to 2010Q2 only (2010Q3 spans the 2010-08-01 cutoff);
  test-train uses up to 2010Q3. Documented in methods.
- UCI licence footer visual confirmation remains publisher's job
  (plan section 2.1); CC BY 4.0 attribution is in every doc.

## Tester first step

Run the mandatory Streamlit smoke on a fresh port >=8502 using the
existing `.venv` (do not reinstall): HTTP 200 on `/` and
`/_stcore/health`, capture real `screenshots/dashboard.png`, kill the
server, verify the port is free — then re-run pytest+coverage, the
offline rebuild hash check, and the section-7 hand validation.
