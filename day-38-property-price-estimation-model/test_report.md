# Day 38 — Property Price Estimation Model: Test Report (Stage 4, Tester)

**Date:** 2026-12-15. **Verdict: CONDITIONAL PASS** — every functional,
data, notebook, smoke and validate gate passes with the exact numbers
below; one minor chart defect (D1, clipped residuals unlabelled) and
two minor/cosmetic observations (D2–D3) are for the optimizer. No
code/docs were edited by the tester. The only files written are this
report and `checkpoint-stage4-tester.md`; the existing screenshot was
verified byte-identical to a fresh capture and was **not** replaced
(§9). No GitHub push/write.

Environment: coder's existing `.venv` (Python 3.12.3), used as-is;
nothing installed. All commands run from inside the day folder unless
stated.

## Gates summary

| Gate | Result |
|---|---|
| Tree vs plan §5 | 51 files = 56 planned − 5 later-role, no extras |
| py_compile / black / ruff / mypy | all exit 0 (17 files) |
| pytest + coverage | 32 passed, 91.31% (gate 30) |
| Offline rebuild | byte-identical, `data_source.json` untouched |
| Notebook | 25 cells, 0 errors, 67,884 B |
| Orchestrator validate | 11/11, no exemption |
| Streamlit smoke | port 8521, HTTP 200 `/` + `/_stcore/health`, screenshot verified, port free |
| Hand validation | ≥$300k bias/MAPE, diffs ≤ $0.005 / 0.000001 pp |
| Charts (5) | legible; D1/D3 cosmetic-minor notes |
| Leakage / licence / caveats | deny-list absent, no CC claim, caveat on all surfaces |

## 1. Tree / file count

51 files on disk excluding `.venv/` and caches — exactly the coder's
claim (56 planned − 5 later-role: `test_report.md`,
`publisher_handoff.md`, checkpoints 4–6; this report + checkpoint 4
bring it to 53). Inventory matches plan §5 file-for-file: config
(`pyproject.toml`, `requirements.txt`, `src/requirements.txt`,
`.gitignore`, `.pre-commit-config.yaml`, `LICENSE`), `src/` 8 `.py` +
requirements, `tests/` conftest + 8 test files, `data/` README +
`data_source.json` + slim raw + 10 processed CSVs, 5 charts,
insights, docs, notebook, screenshot, brief/plan/README, checkpoints
1–3. No extra/clutter files; the git-ignored source download
`data/raw/ames_housing_source.txt` is absent (only the slim extract
is in `data/raw/`). Every file < 1,000,000 B (largest: slim extract
915,024 B); committed `data/` = 1,380,224 B < 5,000,000 B.
`.gitignore` excludes only the exact path
`data/raw/ames_housing_source.txt` (+ synthetic pattern) and does not
exclude `data/` generally; no broad `data/raw/*` pattern.

## 2. Compile / lint / type

- `python -m py_compile src/*.py tests/*.py` → exit 0.
- `black --check src tests` → exit 0, "17 files would be left unchanged".
- `ruff check src tests` → exit 0, "All checks passed!".
- `python -m mypy src tests` (from day folder) → exit 0,
  "Success: no issues found in 17 source files". Matches coder claim.

## 3. Pytest + coverage

`pytest tests/ -q --cov=src --cov-report=term-missing --cov-fail-under=30`
→ **32 passed in 237.06s (wall 4m04s), total coverage 91.31%** (gate
30 reached; matches coder claim exactly, and README quotes the same
single figure). Per module: `app.py` 99% (135 stmts, miss line 252),
`diagnostics.py` 100%, `sql_queries.py` 100%, `model.py` 99%,
`make_charts.py` 97%, `features.py` 95%, `data_pipeline.py` 66%
(170 stmts, 58 miss — live-download path, the expected uncovered
share). Runtime is the frozen RandomForest spec (offline test reruns
the pipeline); within plan's < 5 min target, CI should budget ~4 min.

## 4. Offline pipeline rebuild (byte-identical)

SHA-256 of the slim extract, `data/data_source.json` and all 10
processed CSVs recorded before, then
`python src/data_pipeline.py --offline` → exit 0
("winner=ridge n_primary=2925", 2m43s), hashes after: **diff empty —
all 10 processed CSVs byte-identical, slim extract unchanged
(915,024 B, sha256 `ace6d264…5959b`), `data_source.json` untouched**
(sha256 `3fed3d89…e2e2` before and after). No restore needed; source
download not recreated. Matches coder claim.

## 5. Notebook

- Committed `notebooks/analysis.ipynb`: 25 cells, **0 error cells**,
  67,884 B (< 1 MB), caveat + licence in the first markdown cell.
- Re-executed by tester: `jupyter nbconvert --to notebook --execute
  notebooks/analysis.ipynb --output-dir /tmp` → exit 0 in 8.8s,
  25 cells, 0 error cells (output to `/tmp`, committed file
  untouched). Chart images are relative links
  (`../outputs/charts/01…05_*.png`, all five targets exist), not
  embedded — as the coder documented, to stay under the 1 MB cap.

## 6. Orchestrator validate

From portfolio root: `agents/orchestrator.py --day 38 validate`
(day-venv python; no bare `python` on PATH in this sandbox) →
**11/11 checks passed**, exit 0, 3m30s (pytest inside validate:
32 passed in 196.53s). No exemption used. Data check reports
data/ = 1380 KB, screenshot 170,745 B.

## 7. Leakage, licence, caveats, headline numbers

- **Leakage deny-list:** `src.features.LEAKAGE_DENY_RAW` =
  (`Order`, `PID`, `SalePrice`, `Sale Type`, `Sale Condition`,
  `Mo Sold`, `Yr Sold`, `Misc Val`); clean-name intersection with
  `MODEL_FEATURES` (76) is empty (verified by import, not just
  reading). Numeric (34) + nominal (42) partition is disjoint and
  unions exactly to the 76 model features. Slim extract header:
  80 columns, `PID` and `Order` absent; `Sale Type`/`Sale Condition`/
  `Mo Sold`/`Yr Sold`/`Misc Val`/`SalePrice` present in the slim file
  only as diagnostic/target columns, never features.
- **Licence:** README, `data/README.md`, notebook, `src/app.py`
  methods text and `docs/methods_and_caveats.md` all carry the plan
  §3 wording in substance (freely available with attribution, no
  Creative Commons/public-domain licence stated or claimed, no
  endorsement, identifiers dropped, MIT `LICENSE` covers code/writing
  only in `data/README.md`). Grep for CC0/CC-BY/Creative Commons/
  public domain finds only the "none is claimed" sentences — no CC
  claim anywhere.
- **Caveat framing:** §1.1 historical-sample / not-a-valuation wording
  present above the first result in README, insights, notebook first
  cell, docs, and `src/app.py` (`caveat_banner()` called in all five
  tab functions); regression-to-the-mean warning under the README
  band table, in insights, docs, app Error-by-band tab and chart 03/04
  captions. No `[fill…]`/TODO/placeholder tokens in README, insights,
  data README, docs or app.
- **Headline spot-checks vs processed CSVs — all match at published
  rounding:** winner Ridge (log1p) MAE $13,044.34, RMSE $19,455.32,
  MAPE 7.996891%, median APE 5.363232%, bias −$613.14, within ±20%
  93.504274%, R² 0.938641, RMSLE 0.117057; median baseline MAE
  $55,737.44, $/sq-ft $38,429.73, RandomForest $15,663.23,
  HistGB-log $13,686.53, HistGB-raw comparator $13,706.86
  (`model_comparison.csv`, 6 rows). Winner band MAEs
  $12,858.18 / $9,148.85 / $11,184.95 / $16,097.84 / $28,034.15 at
  n = 237/1,016/798/638/236 (total 2,925), median APEs
  10.346629 / 5.229708 / 4.807864 / 5.046411 / 5.407110%, biases
  +$8,688.31 / +$120.12 / +$676.90 / −$2,949.69 / −$11,156.25
  (`error_by_band.csv`, 30 rows) — README band table and insights
  Finding 2 reproduce these exactly. Sensitivities: temporal 2010
  MAE $14,491.79 (n_eval 341), neighbourhood GroupKFold $14,735.93,
  Normal-only refit $11,187.17 (n_eval 2,412), include-outliers
  $14,925.18 / RMSE $37,019.71 (12 rows); subgroup Normal median APE
  5.098211% vs Abnorml 11.750199% (11 rows); permutation top-5
  overall_qual +$7,088.23, gr_liv_area +$5,227.50, house_age_2010
  +$4,829.13, total_sf +$3,479.98, overall_cond +$2,855.00 (76 rows);
  predicted-band $150k–<$200k ratio p10/p90 0.901416/1.088630, so the
  README what-if interval $144,019–$173,930 = $159,770 × those ratios
  checks out. Processed row counts: model 6, band 30, OOF 2,925,
  permutation 76, sensitivity 12, subgroup 11, predicted-band 5,
  cleaning audit 10, excluded outliers 5, feature dictionary 80.
  `data_source.json`: source 960,807 B / sha256 `6cfe6cb5…cfcc`,
  slim 915,024 B / `ace6d264…5959b`, 2,930×82 → 2,930×80,
  `synthetic: false`.

## 8. Independent hand validation

Different metrics from the coder's (<$100k MAE), recomputed by the
tester from `data/processed/oof_predictions.csv` only (stdlib `csv`,
winner predictions vs actual):

- **≥$300k band bias:** n = 236, mean(pred − actual) =
  **−$11,156.251356** vs `error_by_band.csv` −$11,156.25,
  **diff −$0.001356** (cent-rounding of committed OOF predictions).
- **≥$300k band MAE:** recomputed **$28,034.145339** vs CSV
  $28,034.15, diff **−$0.004661**; median APE recomputed
  **5.407111%** vs CSV 5.407110%, diff **+0.000001 pp**.
- **Overall winner MAPE:** n = 2,925, recomputed **7.996892%** vs
  `model_comparison.csv` 7.996891%, diff **+0.000001 pp**.

All diffs are pure cent/6-dp rounding. (Side-check: predicted-band
≥$300k median APE in `predicted_band_summary.csv`, 5.407110% at
n = 230, coincidentally equals the actual-band figure — recomputed
from OOF predicted ≥ $300k and confirmed genuine, same median row.)

## 9. Streamlit smoke + screenshot (mandatory gate)

Fresh port **8521** (verified free before; coder used 8518, not
reused). `streamlit run src/app.py --server.port 8521
--server.headless true`:

- `GET /` → **HTTP 200** (7,863 B shell); `GET /_stcore/health` →
  **HTTP 200**, body `ok`.
- Fresh real capture via Playwright with cached
  `chromium_headless_shell-1248` `executable_path`, viewport
  1400×1800 (tall), waited for "Ridge (log)" KPI text + settle,
  captured to `/tmp/day38_dashboard_fresh.png`: **170,745 B, md5
  `518efb070f77d79638002f1fe4382519` — byte-identical to the
  committed `screenshots/dashboard.png`** (same size and md5), so the
  existing screenshot is a genuine current capture and was **not
  replaced**. Viewed both: title, 5 tabs, caveat banner above first
  chart, KPIs Ridge (log) / $13,044 / 5.4% / 93.5% / 2,925, median
  caption, actual-vs-predicted scatter with band legend, band-count
  and model-comparison tables — legible, no blank regions (see D2 for
  the table's right-edge truncation in the capture).
- Server killed (actual streamlit pid 14184, after the wrapper pid
  exited), **port 8521 verified free** (`ss` no listener, health
  endpoint unreachable afterwards).
- Server log: no app exception; the only traceback is the known
  sandbox `OSError: [Errno 28] inotify watch limit reached` from
  Streamlit's file watcher (same as coder's run and Day 37) —
  rendering unaffected. Not an app defect, but the log is therefore
  not literally traceback-free in this sandbox.

## 10. Charts — visual check (all 5 PNGs read)

1. `01_price_distribution_bands.png` (79,202 B) — histogram, five
   shaded bands each labelled with n (237/1,016/798/638/236), primary
   median $160,000 dashed line, axis units ($000, nominal 2006–2010),
   source + not-a-valuation caption. Legible; see D3 (x-axis runs to
   ~$750k though primary max is $625,000; the $100–150k / $150–200k
   label boxes overlap slightly).
2. `02_actual_vs_predicted_oof.png` (216,989 B) — winner OOF scatter,
   45° perfect line, ±20% dotted guides, points coloured by actual
   band with n in legend, title annotates MAE $13,044 / MAPE 8.0% /
   93.5% within ±20%. Axes in $000, source + caveat caption. No
   truncation or mathtext mangling ($ signs render correctly in all
   five charts).
3. `03_error_by_price_band.png` (123,259 B) — headline two panels:
   MAE ($) and median APE (%) by band, winner vs both baselines,
   band n labelled, winner bias annotated (+$8.7k … −$11.2k),
   regression-to-the-mean caption. Baseline bars dominate the scale
   (honest, but winner band differences are small on it); bias labels
   sit partly over the orange/green bars yet remain readable (D3).
4. `04_residuals_vs_actual_price.png` (196,314 B) — residual % vs
   actual price, zero line, band shading + labels, rolling-median
   (201 homes) line showing the +12% → −3% regression-to-the-mean
   slope, caption carries the warning. **D1: y-axis is clipped at
   +110% while 4 of 2,925 residuals exceed it (max +393.5%); those
   points sit on the top border with no caption noting the clip.**
5. `05_permutation_importance.png` (96,022 B) — top-15 horizontal
   bars, MAE increase ($000) with ±sd whiskers, order matches
   `permutation_importance.csv` (overall_qual ≈ $7.1k at top),
   not-causal caption. Fully legible, no truncation.

All charts: title, axis units, source note, caveat caption where a
prediction appears, band n where bands are shown — per plan §6.

## 11. Defects

- **D1 (minor, chart honesty — optimizer fix):**
  `outputs/charts/04_residuals_vs_actual_price.png` clips the y-axis
  at +110% (lower −100%); 4 winner OOF residuals exceed +110%
  (max +393.51%, recomputed from `oof_predictions.csv`) and are drawn
  on the top border with no note. Add a caption/annotation ("4 points
  above +110% clipped, max +394%") or an axis break — do not silently
  rescale, the current scale is the readable one. Regenerate via
  `src/make_charts.py` and re-view; no data/metric impact.
- **D2 (minor, dashboard presentation — optimizer discretion):**
  Overview tab's model-comparison dataframe is wider than the
  viewport: in the verified screenshot the `r2` column is cut at the
  right edge and `rmsle` is off-screen (horizontally scrollable in
  the live app, so no data loss, but the published screenshot shows a
  truncated table). Also plan §6.2 lists sample median price among
  the KPI tiles; it is shown as a caption under the five tiles
  instead. Either select/rename columns for display or accept and
  note; if the app changes, recapture the screenshot (fresh port,
  real capture) and update its size/md5 everywhere.
- **D3 (cosmetic):** Chart 01 x-axis extends to ~$750k though the
  primary-sample max is $625,000 (right ~17% empty), and its
  $100k–<$150k / $150k–<$200k label boxes overlap slightly; chart 03
  bias labels overlap neighbouring bars. All text remains legible at
  README width; no data impact.

No critical or major defects. Nothing blocks the optimizer once D1 is
addressed (D2/D3 at optimizer/publisher discretion).

## 12. Plan §8 checklist (tester view)

1. Anchors/data-size/slim without Order/PID/source deleted/
   data_source/licence, no CC claim — PASS (§1, §7).
2. Primary n = 2,925, 5 outliers reported, fixed bands re-asserted
   (237/1,016/798/638/236), no price/residual trimming — PASS (§7).
3. Leakage deny-list enforced + tested, PID in no committed data
   file, train-fold-only preprocessing, structural NA `"None"`,
   schema partition — PASS (§7; preprocessing internals via pytest).
4. Protocol §4.3–4.4 (5-fold seed-42 OOF, baselines per fold, frozen
   specs, raw-HGB comparator excluded, no tuning/holdout) — PASS
   (winner Ridge by OOF MAE among log models, §7; code via pytest).
5. Error-by-band 6×5 with full metric set + RTM warning, overall
   R²/RMSLE, numbers trace to CSVs — PASS (§7, §8).
6. Residual/subgroup/permutation + 4 sensitivities — PASS (§7, §10;
   D1 clip note).
7. Charts 01–05, notebook §6.1 order caveat-first 0 errors, SQL
   Q1–Q6 parity (pytest), no Power BI artefacts — PASS (§5, §10).
8. Dashboard tabs/banner, what-if bounds (pytest clamping + README
   defaults interval verified §7), real screenshot smoke gate —
   PASS (§9; D2 minor).
9. black/ruff/mypy clean, pytest green, coverage 91.31% ≥ 30, one
   figure quoted, offline byte-identical — PASS (§2–§4).
10. Caveats §8.1 on all surfaces, hand validation recorded
    (coder's in `data/README.md`; tester's §8 above) — PASS.
11. Validate 11/11 no exemption — PASS (§6); frozen-tree/root-README/
    live-GitHub items are publisher's (references verified §1, §5).

## Optimizer addendum (2026-12-15, Stage 5 — tester verdict unchanged)

D1–D3 fixed by the optimizer (chart 04 clip caption; Overview median
KPI tile + narrower model-comparison table; chart 01 axis/labels and
chart 03 bias-label backings). Gates re-run: black/ruff/mypy clean
(17 files), pytest **32 passed, coverage 91.34%** (the ONE final
figure; README updated), validate **11/11**, screenshot recaptured on
fresh port 8527 (**168,256 B, md5 `c4af1b119e94f359561ede2333607a2e`**,
HTTP 200 `/` + `/_stcore/health`, port verified free). Processed CSVs
byte-identical. Detail: `checkpoint-stage5-optimizer.md`.
