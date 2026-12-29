# Day 52 — Test report (Stage 4: Tester, 2026-12-29)

Verify only: no code edited, nothing installed (coder's `.venv`, Python
3.12.3), no staging/push. All commands run inside the day folder.

## Verdict

**PASS** (coverage discrepancy below, resolved by optimizer; two minor
chart-label notes, fixed by optimizer). No blocking defect. Headline numbers, leakage
guards, offline reproducibility, hand validation and the mandatory
Streamlit smoke all verified independently.

## Gates (exit codes)

- `.venv/bin/python -m py_compile src/*.py tests/*.py` — OK.
- `.venv/bin/black --check src tests` — exit 0, 15 files unchanged.
- `.venv/bin/ruff check src tests` — exit 0, all checks passed.
- `.venv/bin/python -m mypy src tests` (from inside day folder) —
  exit 0, "Success: no issues found in 15 source files" (~3.7 s).
- `.venv/bin/python -m pytest --cov=src --cov-fail-under=30 -q` —
  exit 0, **26 passed in 62.29 s** (wall 64.7 s).
  **Coverage (one figure): 83.26%** (866 stmts, 145 miss; app.py
  21.05%, exercised by smoke below, not pytest).
  **Discrepancy resolved by Stage 5 optimizer:** the coder checkpoint
  figure was corrected to the tester-measured **83.26%**, now the single
  published figure in README, checkpoints, root README and CHANGELOG.

## Verified headline numbers (from committed CSVs, cross-checked)

Test holdout (train <2010-10-01, window [2010-10-01, 2010-12-01)):
**1,742 eligible** (independently recomputed from extracts: customers
with a train basket and a test-window basket = 1,742), mean relevant
basket 25.085534, median 19, repeat share 0.304080, unseen share
0.041031 (`split_summary.csv`).

Primary slice (`model_metrics.csv`, means re-derived from
`per_customer_test_metrics.csv` 1,742×3 rows — exact match):

| Model | P@5 | P@10 | R@10 | NDCG@10 | HitRate@10 | Coverage@10 |
|---|---|---|---|---|---|---|
| Popularity | 0.094948 | 0.075832 | 0.039135 | 0.092850 | 0.481630 | 0.002607 |
| Item-item CF | 0.173594 | 0.152985 | 0.087286 | 0.175012 | 0.600459 | 0.225756 |
| ALS | 0.188289 | 0.162629 | 0.112333 | 0.197128 | 0.668197 | 0.225235 |

New-item slice (1,622 eligible) P@10: popularity 0.029038,
**item-item 0.060296 (leads)**, ALS 0.055179; NDCG@10 0.033861 /
0.075046 / 0.066794. Bootstrap CIs, segments and cold-start figures
match coder checkpoint exactly (spot-checked against
`bootstrap_ci.csv`, `segment_metrics.csv`, `cold_start_summary.csv`:
701/2,443 cold = 28.69%; Jaccard@10 mean 0.209163, median 0.111111,
n=50 — re-derived from `related_items.csv`).

## Hand validation (plan §7, independent — no `src/` imports)

From committed interaction extracts + `item_catalogue.csv` only:
smallest eligible customer **12349**; first test-window basket invoice
529344 (2010-10-28 08:23), relevant set = **54** distinct items.
Popularity top-10 by catalogue rank: 85123A, 22423, 21212, 22138,
85099B, 20725, 84991, 21080, 22139, 21232 — independently recomputed
from train-window distinct-customer counts (952, 635, 627, 577, 571,
494, 494, 478, 470, 468; ties by stock code), identical ranking.
Hits pattern [0,0,0,0,0,0,0,0,0,1] → **hits@10 = 1, P@10 = 0.100000**;
DCG 0.289065 / IDCG 4.543559 → **NDCG@10 = 0.063621**. Matches the
12349 popularity row in `per_customer_test_metrics.csv` exactly (6 dp).

## Leakage / cohort checks

- Extracts: 379,756 basket lines, min 2009-12-01 07:45, **max
  2010-11-30 19:35 < 2010-12-01** ✓ (disjoint from Days 10–12).
- Test-train (<2010-10-01): 274,585 lines, max 2010-09-30 20:08.
  `item_catalogue.csv` item set (3,836) exactly equals train-window
  item set; distinct-customer counts recomputed independently match
  (top-10 above). Demo recommendation stock codes: 0 outside train
  items; related-items neighbour codes likewise (empty code only on
  the 50 `jaccard_summary` rows, by design).
- `model_meta.csv`: selection_source = validation only, locked
  item-item beta=25/n_neighbours=10, ALS f=32/alpha=5/lambda=0.1,
  runtime ladder step 0. `validation_tuning.csv` has all 9+4 configs
  + popularity, selected flags on the locked configs.

## Offline reproducibility

md5 of all 13 processed CSVs recorded, then
`PYTHONHASHSEED=12345 .venv/bin/python src/data_pipeline.py --offline`
(exit 0, 44.7 s wall): **all 13 files byte-identical** (`md5sum -c`
13/13 OK) under a different hash seed. Pipeline + pytest ≈ 1m50s
wall, well inside the <8 min budget.

## Notebook, charts, frozen tree, data sizes

- `notebooks/analysis.ipynb`: 14 cells (7 code, execution counts
  1–7), **0 error outputs**.
- Exactly 13 processed CSVs and 5 charts. All 5 charts viewed:
  legible, bars from zero, values match CSVs, caveat subtitles
  present. Minor notes (non-blocking): chart 04 "ALS (new_item)"
  label slightly overlaps its marker; chart 05 "4.1%" label is
  clipped at the right edge but readable; chart 01 top-10/top-100
  annotations sit right of their points. Optimizer may fix; not a
  correctness defect.
- Frozen references: every file linked from README / data README /
  insights / methods exists on disk after the smoke screenshot
  (charts 01–05, LICENSE, data files, docs). `requirements.txt` and
  `src/requirements.txt` byte-identical.
- Committed `data/` total **2,362,799 B** (excl. gitignored
  zip/xlsx); largest file `interactions_2010Q4.csv.gz` 378,925 B —
  every file <1 MB, total <5 MB ✓. `.gitignore` excludes
  `data/raw/*.zip`/`*.xlsx`, does not exclude `data/` or `*.csv.gz`.

## Mandatory Streamlit smoke

Fresh port **8504** (checked free beforehand; never 8501):
`.venv/bin/streamlit run src/app.py --server.port 8504
--server.headless true`. HTTP **200** on `/` (7,863 B) and HTTP
**200** on `/_stcore/health` (body `ok`); server log clean (startup
lines only, no errors/tracebacks). Real full-page screenshot via
Playwright (cached chromium headless shell 1248, explicit executable
path, viewport 1400×1100) saved to `screenshots/dashboard.png`:
**105,582 B, 1400×1100 PNG**. `.gitkeep` removed (Day 51 pattern:
screenshots/ contains only dashboard.png). Screenshot visually
verified: title, fit-cutoff/cohort caveat header, KPIs Eligible test
customers 1,742 / Train items 3,836 / Popularity P@10 0.0758 / Best
P@10 (als) 0.1626, 5 tabs, sampled customer 12645 with popularity /
item_item / als top-10 tables and labelled cold-start fallback — no
error rendering. Server killed (child PID 10935 after wrapper exit);
port 8504 verified free (no listener, curl fails, no streamlit
process).

## Defects / notes for optimizer

1. Coverage: **83.26%** everywhere (discrepancy resolved by optimizer, see above).
2. Minor chart label overlaps/clipping (04, 05) — optional fix; if
   charts are regenerated, re-verify values against CSVs.
3. Nothing else. UCI licence-footer visual check remains publisher's
   (plan §2.1).
