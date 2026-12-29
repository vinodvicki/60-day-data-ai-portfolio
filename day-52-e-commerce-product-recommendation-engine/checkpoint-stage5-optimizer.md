# Checkpoint — Stage 5 Optimizer (Day 52, 2026-12-29)

Release-ready tree only: no push, no staging, no live refetch.
Tester PASS reused; fix only clear gaps.

## Changes made

- **Coverage unified to 83.26%** (tester-measured; re-measured below):
  day `README.md` gained the Day-51-format tests line (26 passed,
  coverage 83.26%); `checkpoint-stage3-coder.md` figure corrected with
  an optimizer note; `test_report.md` and
  `checkpoint-stage4-tester.md` discrepancy notes updated to
  "resolved" (old figure removed — grep finds no other coverage
  figure in day docs, root README or CHANGELOG). Root README (table
  row + headline paragraph) and CHANGELOG Day 52 entry carry 83.26%.
- **Chart label fixes (trivial, `src/make_charts.py` only):** chart 04
  labels now sit right of markers with xlim (0, 31) / ylim (0, 0.185)
  (ALS new-item label no longer overlaps the item-item marker, ALS
  primary label no longer clipped at top); chart 05 segment labels
  capped at x=96.5, fontsize 9 ("4.1%" fully inside). Charts
  regenerated via `make_charts.py` and 04/05 re-viewed legible
  (04: 58,444 B; 05: 53,137 B). Charts are not byte-compared
  (`test_offline.py` compares processed CSVs only); all 13 processed
  CSVs md5-unchanged after chart regeneration, and the full pytest
  run below (incl. `test_offline.py`, `test_make_charts.py`) passed.
- **Root files:** local root verified at Day 51 state before editing
  (Day 51 ✅ Done 2026-12-28, 52–60 Planned; live-head check is
  publisher's). Root `README.md`: Day 52 table row in Day 51 format
  (UCI 502 / DOI / CC BY 4.0, disjoint-cohort restriction, 1,742
  eligible, P@10 0.075832 / 0.152985 / 0.162629 with bootstrap CIs,
  new-item 0.060296 lead, coverage@10, wholesale/offline caveats,
  pytest 26/26, coverage 83.26%, ✅ Done 2026-12-29), 53–60 Planned,
  Day 52 headline-findings paragraph after Day 51's with insights
  link. Root `CHANGELOG.md`: `## 2026-12-29 — Day 52: E-commerce
  Product Recommendation Engine` entry above Day 51's, mirroring its
  structure (source/hashes/extract sizes, cohort decision, protocol,
  locked hyperparameters, headline metrics, caveats, test counts,
  coverage 83.26%).
- No other code/doc changes. `requirements.txt` and
  `src/requirements.txt` verified identical, exact `==` pins (Day 51
  pins + `openpyxl==3.1.5`); `.gitignore` per plan (Day 51 list +
  `data/raw/*.zip`/`*.xlsx`; `data/` and `*.csv.gz` not excluded);
  `screenshots/dashboard.png` present, 105,582 B (tester capture);
  exactly 13 processed CSVs, 5 charts.

## Verified numbers (against committed CSVs)

Every published number spot-verified against `data/processed/*.csv`:
test primary P@10 0.075832 / 0.152985 / 0.162629, P@5, NDCG@10,
Recall@10, HitRate@10, coverage@10 (`model_metrics.csv`); new-item
P@10 0.029038 / 0.060296 / 0.055179 (1,622 eligible); bootstrap CIs
(`bootstrap_ci.csv`); segments (`segment_metrics.csv`); split/cold
(1,742 eligible, mean relevant 25.085534, repeat 0.304080, unseen
0.041031, cold 701/2,443 = 28.69%); basket/popularity (median 16,
mean 20.874725, top-10 share 0.029334, top-100 0.171789, top-500
0.509373, top item share 0.269079); cohort/funnel (385,427 / 4,239 /
3,998 / 18,192 / 379,756); validation tuning/locked configs
(β=25, n=10, P@10 0.197660; ALS f=32, α=5, λ=0.1, 0.198050;
popularity 0.094852); Jaccard@10 mean 0.209163, median 0.111111,
range 0.000–0.818 (re-derived, n=50). README, insights, methods,
data README and the new root entries all match; no number corrected
other than coverage.

## Gates (re-run after chart change, inside day folder, `.venv`)

- `black --check src tests` clean (15 files); `ruff check src tests`
  clean; `python -m mypy src tests` clean (15 files).
- `pytest --cov=src --cov-fail-under=30 -q`: **26 passed in 67.92 s,
  coverage 83.26%** (866 stmts, 145 miss; app.py 21.05% — smoke, not
  pytest). Single final figure confirmed post-change.

## Gaps for publisher

- **UCI licence footer visual confirmation** on the live UCI 502
  page before push (plan §2.1), recorded in `publisher_handoff.md`;
  CC BY 4.0 attribution is in every doc.
- Live-head verification that local root matches live Day 51 state
  before pushing root edits; frozen-tree check (charts, screenshot,
  CSVs referenced by READMEs all present locally); workbook/zip in
  `data/raw/` are gitignored — confirm absent from staged files.
- Dependabot: `.github/dependabot.yml` enumerates only root + Days
  01–12 (no Days 13–51 entries), so no lone Day 52 entry was added;
  publisher/Victor to decide whether to backfill all days or leave.
- Nothing else open; no refactor, no live refetch done.

## Publisher first step

Frozen-tree check + UCI licence-footer visual confirm, then stage
day folder + root README/CHANGELOG and verify live rendering.
