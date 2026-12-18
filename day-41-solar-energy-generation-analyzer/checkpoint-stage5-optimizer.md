# Checkpoint — Stage 5 Optimizer (Day 41, 2026-12-18)

## What was produced / edited

- `src/app.py` — trivial display-only fix for the tester's clipped
  coefficients column: the dataframe call now renames
  `coefficient_raw`/`coefficient_standardised` to `coef_raw`/`coef_std`
  and shortens feature labels (drops `_5city_mean` suffixes) for
  display only; committed CSV unchanged. Written as the same single
  statement so statement/coverage counts are unchanged.
- `screenshots/dashboard.png` — recaptured after that fix (Streamlit
  smoke, fresh port 8504, HTTP 200 on `/` and `/_stcore/health`,
  Playwright 1400×3800, server killed, port verified free):
  494,777 B (<1 MB), sha256
  `2d6ced36da420692485170d1c1bc130ceadf4e23bcc8cde83820424b4fb598c0`;
  `coef_std` column now fully visible (values checked in the capture).
  Supersedes the coder/tester capture size (495,017 B) quoted in
  `test_report.md`/checkpoints 3–4, which were accurate when written.
- `checkpoint-stage3-coder.md` — data-total arithmetic corrected
  in place: 2,131,683 B → **2,131,866 B** (actual file sum, +183 B),
  with an optimizer correction note; this file is in the plan §12
  upload set (group 06-day-root).
- Portfolio-root `README.md` (plan §11): `| 41–60 | … | Planned |`
  replaced by the Day 41 row (✅ Done (2026-12-18), Energy &
  Sustainability, headline r / city-yield gap / holdout WAPE,
  pytest 36/36) followed by `| 42–60 | See the roadmap catalog |
  — | Planned |`; "Day 41 headline findings" paragraph added after
  the Day 40 paragraph, before "Roadmap phases", mirroring Day 40's
  format (sources/licences, exact numbers, caveats, tests 36/36,
  coverage 76.17%). Local root was already synced after Day 40;
  sanity-diffed structure only (no GitHub fetch, per task) — Day
  37–40 rows/paragraphs untouched, insertions only.
- Portfolio-root `CHANGELOG.md` (plan §11): new entry
  `## 2026-12-18 — Day 41: Solar Energy Generation Analyzer`
  inserted immediately before the Day 40 entry (below the standing
  Unreleased section, mirroring Day 40 placement), one dense
  paragraph: sources/window/rows, methods (CF proxy, PR 0.80,
  holdout), headline numbers, caveats, pytest 36/36, coverage
  76.17%, black/ruff/mypy, validate 11/11, offline byte-identical.
- This checkpoint. No refactor, no live refetch, no push, no
  day-log/memory edits.

## Verified numbers (every published number spot-checked vs committed CSVs)

Systematically recomputed from `data/processed/*.csv` +
`data/raw/*.csv` + `data/data_source.json` and compared with day
`README.md`, `outputs/insights_summary.md`,
`docs/methods_and_caveats.md`, `data/README.md`, `plan.md`,
checkpoints 1–4 and `test_report.md` — all match at published
rounding, no other corrections needed:

- Window 2024-01-01→2026-12-17, 1,082 daily rows; 34,728 SMARD
  hourly rows (8,760+8,784+8,760+8,424); 5,410 city-days;
  `synthetic: false`; cross-check 0.00% ×3 days (data_source.json);
  2026 partial = 351 days; monthly table 180 rows.
- Mean feed-in 203.882→203.88 GWh; peak 2026-05-28 524.946→524.95
  GWh, peak hour 57.67 GW; min 2025-01-05 9.09 GWh.
- Correlations: pooled radiation 0.970262→0.970, cloud −0.635805→
  −0.636, temperature 0.770220→0.770 (n=1,082); per-year radiation
  0.981/0.977/0.978; per-city Frankfurt 0.947 highest, Munich
  0.908 lowest.
- City yield PR 0.80: Munich 2.900, Frankfurt 2.773, Berlin 2.671,
  Cologne 2.669, Hamburg 2.518 kWh/kWp/day; gap 0.382, +15.1928%→
  +15.2%; annualised ≈1,059 vs ≈920; PR 0.75/0.85 Munich
  2.719/3.081, Hamburg 2.360/2.675; ±6.25% per 0.05 PR (insights).
- Realised yield 54.75/59.63/65.92 GWh per kWh/m² (+8.9% 2025);
  trailing P99 36.189→51.271 GW (+41.7%); mean CF proxy
  0.189/0.194/0.206 by year, 0.196 overall.
- Holdout 865 train / 217 test (2026-05-15–2026-12-17): ridge
  WAPE 9.167615→9.17%, MAE 24.36, RMSE 29.49, R² 0.959, bias
  −10.69; OLS 12.78%, bias −29.81; seasonal-naïve 29.99%, bias
  −47.89. Coefficients: radiation raw +58.45, standardised
  +120.25; cloud −0.388/−9.21; temperature +0.545→+0.55 GWh/°C;
  trend +14.44 GWh/day/yr = 7.7% of train mean 188.37.
- Diurnal: summer peak 37.43 GW at 13:00 Berlin, winter 11.71 GW
  at 12:00. Night floor ≈53 MWh/h as documented.
- File/data sizes: data/ total 2,131,866 B, largest file
  `city_daily_yield.csv` 420,290 B; 5 chart sizes and doc sizes in
  checkpoint 3 all confirmed; plan/checkpoint 1–2 figures are
  frozen parameters/probe estimates (≈1,075 rows etc.), superseded
  by the exact values above and labelled as expectations.
- Coverage: single figure **76.17%** verbatim in day README,
  checkpoints 3–4, test report, and the new root README/CHANGELOG
  additions; no variant anywhere (grep-verified).

## Gate re-runs after edits (all exit 0)

- `black --check src tests` clean (11 files); `ruff check src
  tests` clean; `mypy src tests` inside day folder clean (11 files).
- `pytest --cov=src --cov-fail-under=30 -q`: **36 passed, coverage
  76.17%** (621 stmts, 148 miss — identical to tester).
- Streamlit smoke port 8504: HTTP 200 `/` + `/_stcore/health`,
  clean log, screenshot recaptured (above), server killed, port
  verified free (curl exit 7).
- `python agents/orchestrator.py --day 41 validate` from portfolio
  root: **11/11**, exit 0 (data/ = 2132 KB, screenshot 494,777 B,
  pytest 36 passed).

## Known gaps

- Blocking: none. The tester's two minor notes are both fixed
  (clipped column, 183 B data total).
- By design (disclosed everywhere): 2026 partial year, seasonally
  narrow holdout, CF proxy not nameplate, PR assumed, unweighted
  5-city mean, feed-in excludes self-consumption, raw hourly
  weather cache hash-only provenance.
- Root README/CHANGELOG were updated from the local copies (synced
  after Day 40) without fetching GitHub, per task; publisher must
  still diff against live root files before staging groups 12–13
  (plan §11/§12) in case live wording moved.

## Next role's first step

Publisher: frozen-tree check (every README-referenced file exists,
incl. new 494,777 B screenshot), diff local root README/CHANGELOG
against live, then stage the 13 plan-§12 groups in order
(binaries first, sha256-verified staged copies, PUSH_PLAN.md) —
only the publisher touches GitHub.
