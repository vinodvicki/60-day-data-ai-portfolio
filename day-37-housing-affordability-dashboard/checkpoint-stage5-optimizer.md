# Day 37 — Checkpoint Stage 5: Optimizer

**Date:** 2026-12-14. **Role:** optimizer only — fix clear gaps, no
refactor, no live re-fetch, no GitHub. Root README/CHANGELOG left to
the publisher (see §4).

## 1. Fixes (tester defects D1–D3, all fixed)

- **D1 (doc):** `README.md` coverage parenthetical corrected. It no
  longer claims app.py is smoke-tested-not-pytest-covered / the
  largest uncovered share. It now states the final figure (below):
  app.py is 100% pytest-covered via Streamlit AppTest and also
  smoke-tested; the largest uncovered share is `data_pipeline.py`
  at 61% (live-download builders).
- **D2 (plan §6):** `src/app.py` States tab now renders the
  2021-vs-2025 price-to-income ranking as a plotly dumbbell (all 51
  states ranked by 2025, 2021 grey / 2025 orange markers with
  connectors, MOE caption), replacing the dataframe. Verified
  visually in a scrolled States-tab capture: all 51 state labels
  shown (y-axis `dtick=1`; the first render skipped alternate
  labels and was corrected), HI/CA at top, WV at bottom, DC/LA
  falls visible. Static chart 05 remains the same dumbbell.
- **D3 (cosmetic):** `src/make_charts.py` chart 03 top panel now
  sets integer x-ticks `[2021, 2022, 2023, 2024, 2025]`. Chart
  regenerated (`outputs/charts/03_indexed_trends_fhfa_crosscheck.png`
  188,052 B, md5 `28fb9e1cc62b8a576c80fc2bbb1bdda3`, was 193,676 B)
  and viewed: integer year ticks, lines/endpoints unchanged
  (≈116.5 / 122.8 / 134.7).

No other code/docs changed except the addenda in §3 and this file.
Notebook untouched (not re-executed by optimizer; tester verified
nbconvert 0 errors and neither app nor chart code feeds it).

## 2. Final verified numbers (coder's `.venv`, Python 3.12.3)

- `black --check src tests` clean (15 files); `ruff check src tests`
  clean; `python -m mypy src tests` from the day folder clean
  (15 source files).
- `pytest tests/ -q --cov=src --cov-report=term-missing
  --cov-fail-under=30` → **30 passed, coverage 82.57%** — the ONE
  final coverage figure (README and the §3 addenda quote 82.57%
  verbatim; insights quotes no coverage). Per module: app.py 100%
  (104 stmts), affordability_metrics.py 100%, tile_map.py 100%,
  sql_queries.py 99%, make_charts.py 96%, data_pipeline.py 61%
  (116 missed, live-download builders). Test count unchanged (30);
  coverage moved from the tester's 82.24% only because the new
  dumbbell/tick lines are covered.
- Offline rebuild (chart code touched, so re-run):
  `python src/data_pipeline.py --offline` exit 0; SHA-256 check of
  `data/data_source.json` + all 7 processed CSVs before/after —
  **all byte-identical, `data_source.json` untouched**; the 13
  downloads were not recreated.
- Streamlit smoke (app changed, so re-run): fresh port **8504**,
  `GET /` HTTP 200 (7,863 B), `GET /_stcore/health` HTTP 200 `ok`;
  real full-page screenshot via Playwright + cached
  `chromium_headless_shell-1248` `executable_path`, viewport
  1600×1400, waited for KPI text and tile-map image, States tab
  dumbbell checked, back to Overview for the final capture.
  **Final `screenshots/dashboard.png`: 211,107 B, md5
  `ec8d78b7066121f8342e7b59a819bd46`** (supersedes tester's
  211,100 B / `3bc8f3d9…` and coder's 190,071 B). Viewed: title,
  5 tabs, caveat banner above first chart, KPIs 4.10 years / 19.9%
  / HI 7.9 / WV 2.8 / 15.9, attribution, both tile panels legible.
  Server killed, **port 8504 verified free**, health endpoint
  unreachable after. Only log traceback is the known sandbox
  inotify watch-limit OSError (watcher), no app exception.
- Orchestrator validate from portfolio root:
  `python agents/orchestrator.py --day 37 validate` → **11/11
  checks passed**, no exemption.
- Pins: `requirements.txt` and `src/requirements.txt` identical,
  every line `==`-pinned (pandas 3.1.1, numpy 2.5.5, matplotlib
  3.11.2, plotly 7.1.0, streamlit 1.67.0, requests 2.34.2,
  pytest 9.2.0, pytest-cov 7.1.0, jupyter 1.1.1, nbformat 5.11.1),
  both headers say Day 37. No new dependency (plotly graph_objects
  is part of the pinned plotly).
- `.gitignore` exact per plan §5: all 13 download paths present as
  exact lines and **absent on disk** (verified one by one), no
  broad `data/`/`data/raw/*` pattern, slim extracts committed.
  Committed `data/` = 1,383,751 B, largest file 509,595 B, every
  file < 1 MB.
- Frozen-tree references in README/insights/data README/docs all
  exist on disk (5 charts 217,852 / 105,354 / 188,052 / 348,272 /
  142,839 B, screenshot, `data/README.md`, `data/data_source.json`,
  `data/raw/zhvi_state_monthly.csv`,
  `docs/affordability_definitions.md`, `src/sql_queries.py`,
  `src/tile_map.py`). No `[fill…]`/TODO/placeholder tokens in
  README, insights, data README, docs or app.
- Published-number spot-audit against committed CSVs (all surfaces,
  D1-type check): 2025 median PTI 4.101947→4.10 (2021 4.059157→
  4.06), HI 7.889892→7.89, WV 2.800515→2.80, CA 7.467282→7.47;
  rent-to-income median 19.889035%→19.89% vs 18.732866%→18.73%,
  FL 27.697103%→27.70% (PTI 4.756008→4.75), ND 15.760623%→15.76%,
  MT PTI 5.913645→5.91 / rent 18.801800%→18.80%; median-state
  growth ZHVI +16.54% / income +22.84% / rent +34.65% nominal,
  PTI rose 29/51; FHFA−ZHVI median gap +6.471546→+6.47 pp, VT
  +18.418846→+18.42 (FHFA +39.78%, ZHVI +21.36%), CA −2.463791→
  −2.46; metro PTR 2026-10 U.S. 15.866581→15.87, SF 27.291673→
  27.29, Chicago 13.960348→13.96, U.S. 13.883596→13.88 in 2015-01,
  +14.282933%→+14.28%. Row counts: panel 255, metro monthly 3,692
  (26×142), metro latest 26, FHFA cross-check 102 (51 SA + 51 NSA),
  trend 1,377, ACS slim 255, metro slim 3,692, FHFA slim 10,914,
  ZHVI state 51. Data README hand-validation inputs (CA 2025
  $762,850.08 / $102,159 / $2,160) match the panel. No mismatch
  and no other D1-type false claim found.
- Gate caches cleaned after final gates (`__pycache__/`,
  `.pytest_cache/`, `.mypy_cache/`, `.ruff_cache/`, `.coverage`
  removed; `.venv/` kept for the publisher/validate, git-ignored).

## 3. Addenda (figure changed, history not rewritten)

Optimizer addenda appended to `checkpoint-stage3-coder.md`,
`checkpoint-stage4-tester.md` and `test_report.md` recording the
final 82.57% coverage and 211,107 B screenshot as superseding
their stage figures. Historical numbers in those files are
unchanged.

## 4. Root docs — publisher's, not optimizer's

Per plan §9 and the Day 36 pattern, root README/CHANGELOG are
built by the publisher from the remote head at staging time; the
optimizer did **not** edit local root files as final. Publisher
must: Day 37 row Done with date, sector **Housing**, phase
**Phase 3 — Domain analytics + risk (Days 31–45)**, planned range
updated to 38–60, headline paragraph from the filled §6 numbers
(4.10 / HI 7.89 / WV 2.80; 19.89% vs 18.73%; +16.54%/+22.84%/
+34.65%, 29/51; FHFA gap +6.47 pp; metro U.S. 15.87, SF 27.29,
Chicago 13.96), coverage quoted as **82.57%** if quoted at all,
CHANGELOG `## <date> — Day 37` above Day 36 preserving all prior
entries, day-log BUILT/VERIFIED/STAGED FOR PUSH (not live) until
the parent confirms the push.

## 5. Known gaps

None blocking. Carried caveats only: MT (2005) / ND (2009) /
NM+WY (2002) late ZHVI starts (documented, panel years complete);
`national_trend_indexed.csv` carries median-state ZHVI back to
2015 with income/rent blank before 2021 (tester-noted, values
correct, chart/app filter to 2021–2025); sandbox inotify
watch-limit traceback in the Streamlit log (not an app defect).

## 6. Publisher's first step

Frozen-tree check immediately before staging (every README/
data README/insights reference exists — verified in §2, re-verify
at stage time; 13 downloads absent; screenshot 211,107 B md5
`ec8d78b7066121f8342e7b59a819bd46`; clean any gate caches the
validate re-run recreates), then root README/CHANGELOG per §4
from the verified remote head, stage the push folder, and verify
the live GitHub page renders after the parent pushes.
