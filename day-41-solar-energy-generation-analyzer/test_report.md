# Test Report — Day 41 Solar Energy Generation Analyzer (Stage 4 Tester, 2026-12-18)

Independent verification in the coder's existing `.venv` (Python 3.12.3);
nothing provisioned or installed, no code edited, no live refetch.
**Verdict: PASS — no blocking defects.** Two minor non-blocking notes
at the end.

## Commands and exit codes (all exit 0 unless stated)

| Check | Command (from day folder unless noted) | Result |
|---|---|---|
| Compile | `.venv/bin/python -m py_compile src/*.py tests/*.py` | exit 0 |
| Format | `.venv/bin/black --check src tests` | exit 0, 11 files unchanged |
| Lint | `.venv/bin/ruff check src tests` | exit 0, all checks passed |
| Types | `.venv/bin/mypy src tests` (inside day folder) | exit 0, no issues in 11 files |
| Tests, day folder | `.venv/bin/python -m pytest --cov=src --cov-fail-under=30 -q` | **36 passed, coverage 76.17%** (621 stmts, 148 miss; app.py 13.92% is the expected smoke-only share), exit 0 |
| Tests, repo root | `day-41-.../.venv/bin/python -m pytest day-41-.../tests --cov=day-41-.../src --cov-fail-under=30 -q` | **36 passed, coverage 76.17%**, exit 0. Literal `--cov=src` from root also 36 passed / 76.17% |
| Offline pipeline | `sha256sum data/processed/*.csv data/data_source.json` → `.venv/bin/python src/data_pipeline.py --offline` → re-hash + `diff` | exit 0 ("offline rebuild: 1082 daily rows"); **all 9 processed CSVs + `data_source.json` byte-identical**, provenance not clobbered |
| Notebook | `.venv/bin/jupyter nbconvert --to notebook --execute notebooks/analysis.ipynb --output /tmp/d41_analysis_executed.ipynb` | exit 0; 11 cells (6 code), **0 error cells**; committed notebook hash unchanged (output written to /tmp only) |
| Orchestrator | from portfolio root: `day-41-solar-energy-generation-analyzer/.venv/bin/python agents/orchestrator.py --day 41 validate` | **11/11 checks passed**, exit 0 (incl. data/ = 2132 KB, screenshot 495017 bytes, pytest 36 passed) |
| Streamlit smoke | `.venv/bin/streamlit run src/app.py --server.port 8503 --server.headless true` (fresh port, coder used 8502) | HTTP **200** on `/` (7,863 B) and **200 "ok"** on `/_stcore/health`; clean log (startup lines only, no errors/warnings); real screenshot recaptured (below); server killed, **port 8503 verified free** (`ss` no listener, curl exit 7, no Streamlit process) |

## Screenshot

Recaptured during smoke at 1400×3800 with a real wait for rendered
content (Playwright from an existing sibling venv, cached Chromium;
first headless `--virtual-time-budget` attempt caught the loading
skeleton, 25,327 B, discarded — same trap the coder noted).
Tester capture: 573,114 B, content identical to the coder's
(KPIs 203.9 / 524.9 GWh, Munich 2.90, r 0.970, ridge WAPE 9.17%).
Coder's capture is smaller, so it was **kept unchanged**:
`screenshots/dashboard.png` = **495,017 B** (<1 MB), sha256
`f3ea559445664bf3a8c89849f322f9c72a81b3182f36dce4d6c0783cf9c8d3c2`
before and after.

## Hand validation (independent of the coder's ridge-WAPE check)

From the **raw** committed `data/raw/openmeteo_city_daily_weather.csv`
(mean radiation × PR 0.80, n = 1,082 days/city):

- Munich 3.625109 × 0.80 = **2.900087 kWh/kWp/day** (coder 2.900, diff +0.000087)
- Hamburg 3.146994 × 0.80 = **2.517595 kWh/kWp/day** (coder 2.518, diff −0.000405)
- Gap 0.382492 kWh/kWp/day = **+15.1928%** (coder +15.2%, diff −0.0072 pp);
  annualised ≈1,059 vs ≈920 kWh/kWp. Ranking Munich > Frankfurt
  2.772955 > Berlin 2.670534 > Cologne 2.669280 > Hamburg confirmed;
  processed `city_daily_yield.csv` means identical.

## Spot-checks of coder claims vs committed CSVs (all confirmed)

- Window **2024-01-01 → 2026-12-17, 1,082 rows**, no duplicate dates,
  no nulls in `daily_solar.csv`; `data_source.json` `synthetic: false`.
- Radiation **r = 0.970262** (cloud −0.635805, temperature 0.770220);
  per-year 0.981 / 0.977 / 0.978; per-city Frankfurt 0.947 highest,
  Munich 0.908 lowest.
- Mean feed-in 203.882 GWh; peak 2026-05-28, 524.946 GWh (peak hour
  57.67 GW); min 2025-01-05, 9.09 GWh.
- Trailing P99 hourly **36.189 → 51.271 GW (+41.7%)**; mean CF proxy
  0.189 / 0.194 / 0.206 by year, 0.196 overall.
- Holdout 865 train / 217 test (2026-05-15–2026-12-17), recomputed
  from `holdout_predictions.csv`: ridge **WAPE 9.167615%** (winner),
  OLS **12.777055%**, seasonal-naïve **29.991002%**; biases
  −10.69 / −29.81 / −47.89 GWh — all match `holdout_metrics.csv`
  and README/insights rounding.

## Charts, README, data, secrets

- All **5 PNGs viewed at full size**: legible titles/units/legends,
  attribution + caveats on-chart (feed-in excludes self-consumption,
  ERA5 modelled, PR 0.80 assumed, CF proxy, seasonally narrow
  holdout). Sizes 377,128 / 247,337 / 216,748 / 329,428 / 164,090 B.
- README: all 12 local referenced files exist (LICENSE, data README +
  `data_source.json`, methods doc, notebook, 5 charts, insights,
  screenshot); headline numbers above match the CSVs; "36 passed /
  76.17%" present and correct.
- Data sizes: largest file `city_daily_yield.csv` 420,290 B (<1 MB);
  `data/` total 2,131,866 B (<5 MB). `.gitignore` has no `data/`
  exclusion (only `data/raw/openmeteo_hourly_*.json` cache +
  synthetic patterns).
- Secrets scan (`api key|secret|password|token|AKIA|ghp_|sk-…`,
  excluding `.venv`): only prose mentions (rejected ENTSO-E token,
  "no secrets" plan text, `.streamlit/secrets.toml` ignore rule) —
  no credential values. Orchestrator's own scan also PASS.

## Defects / gaps

- **Blocking: none.**
- Minor (cosmetic, non-blocking): in the dashboard screenshot the
  "Regression coefficients" table's rightmost column
  (`coefficient_standardised`) is clipped at the panel edge in both
  the coder's and tester's captures; values are partially cut.
  Optimizer may widen/rename if trivial, else leave — data itself is
  correct in `regression_coefficients.csv`.
- Minor (doc arithmetic): coder checkpoint states committed data
  total 2,131,683 B; actual file sum is 2,131,866 B (+183 B).
  No limit impact.
- By design (already disclosed everywhere): 2026 partial year,
  seasonally narrow holdout, CF proxy not nameplate, PR assumed,
  unweighted 5-city mean, feed-in excludes self-consumption, raw
  hourly weather cache not retained (hashes + URLs in
  `data_source.json`).

## Next role's first step

Optimizer: diff root README/CHANGELOG against the live files, apply
only the Day 41 additions per plan §11 using the verified figures
above verbatim (36 passed, 76.17%, r 0.970, Munich +15.2% over
Hamburg, ridge WAPE 9.17%), then re-run pytest + mypy if anything
in the day tree changes.
