# Data provenance — Day 23 AI-Powered Bug Report Classifier

## Source

- **Provider:** GitHub REST API, `https://api.github.com`, no key required
  (unauthenticated fetch; optional `GITHUB_TOKEN` env var raises core
  60 → 5,000 req/hr — not used for this fetch, and never committed).
- **Endpoint (only one used):**
  `GET /repos/{repo}/issues?state=all&per_page=100&page=1..5`
  plus one free `GET /rate_limit` quota check before fetching.
  No search calls were used for training rows.
- **Reference / fetch date:** 2026-11-30. Fetch started 07:17:27 PST and
  completed all 9 repos in one run.
- **Repos (canonical names only):** vercel/next.js, rust-lang/rust,
  kubernetes/kubernetes, pandas-dev/pandas, react/react,
  microsoft/TypeScript, microsoft/vscode, tensorflow/tensorflow,
  nodejs/node. pytorch/pytorch was **not** fetched: the research brief
  (§1.3) found 36/36 of its sampled issues carried triage/module labels
  only, with no verified category label — it stays rejected.
- **Attribution:** Data: GitHub REST API (https://api.github.com), fetched
  2026-11-30. Issue text © the respective project owners and reporters;
  GitHub and the GitHub logo are trademarks of GitHub, Inc.

## Fetch outcome

- **Fetch budget:** ≤5 pages/repo × 9 repos = ≤45 core calls (15 spare of
  the 60/hr unauthenticated budget). **Actual: 45 core calls** — every repo
  needed all 5 pages; no repo hit the 120-labeled stop-early before page 5.
- **Quota incident:** the shared-IP core pool sat at 0 for ~40 minutes
  (resets sliding 06:58 → 07:12 → 07:33 PST), then opened at 59 on a fresh
  window. The quota check and the fetch share one `requests.Session`, so
  the gate and the fetch draw from the same quota pool — an earlier passing
  gate (59) followed by a 403 on the very first fetch call showed the
  VM's egress is NAT'd across several IPs with independent pools. Core
  calls were paced ~1.5 s apart; no retry hammering.
- **No repo dropped** by the <20-labeled-in-5-pages rule (lowest: react,
  45). vscode / tensorflow / nodejs, never probe-verified before this
  fetch, confirmed on their first fetched pages (66 / 46 / 57 labeled).
- **Per-repo fetch log** (also in `data/processed/data_source.json`):
  pages fetched 5 for every repo; `items_seen` / `prs_dropped` /
  `unlabeled_dropped` are recorded as **null (unknown), not zero** — the
  per-repo counts lived only in memory when `process()` raised on the
  1-class model (see "Amendment" below) and were never written out, so
  the PR/unlabeled split is not recoverable without re-fetching. Known
  totals: 4,500 items fetched (5 pages × 100 × 9 repos), 680 labeled
  kept, so 3,820 items were dropped as PRs or unlabeled.

  | Repo | Labeled kept | Raw file | Bytes | md5 (first 8) |
  |---|---|---|---|---|
  | vercel/next.js | 47 | `next_issues.json` | 114,798 | 57fb5c8b |
  | rust-lang/rust | 124 | `rust_issues.json` | 289,300 | 7c61260c |
  | kubernetes/kubernetes | 101 | `kubernetes_issues.json` | 243,522 | cc58dcb4 |
  | pandas-dev/pandas | 57 | `pandas_issues.json` | 122,344 | 6e296590 |
  | react/react | 45 | `react_issues.json` | 82,128 | 7f431eda |
  | microsoft/TypeScript | 137 | `typescript_issues.json` | 319,860 | 31f8a6b1 |
  | microsoft/vscode | 66 | `vscode_issues.json` | 142,067 | 3693adbf |
  | tensorflow/tensorflow | 46 | `tensorflow_issues.json` | 115,156 | 5372a43f |
  | nodejs/node | 57 | `nodejs_issues.json` | 113,536 | e085a516 |
  | **Total** | **680** | — | **1,542,711** | — |

- **Fields kept per issue** (trimmed at fetch time; everything else
  dropped, in particular the full `user` object — `user.login` only —
  `assignees`, `reactions`, `timeline_url`, API links): `number`, `title`,
  `body` (truncated to 2,000 chars), `labels` (names only), `state`,
  `created_at`, `closed_at`, `comments`, `repo`, `html_url`, `user_login`.
  Items with a `pull_request` key were dropped before any counting.
  Every raw item was verified: exactly the 11 kept keys, body ≤2,000
  chars, no `pull_request` items, labels non-empty.

## Row counts and coverage

Label→category mapping (plan §3.1, priority
bug > performance > feature > documentation > question, first match
wins). Counts below are pooled from the committed raw files with that
mapping, including the 2026-11-30 amendment (see below).

| Repo | Kept | bug | feature | performance | documentation | question | No category label |
|---|---|---|---|---|---|---|---|
| vercel/next.js | 47 | 0 | 0 | 3 | 0 | 0 | 44 |
| rust-lang/rust | 124 | 76 | 5 | 0 | 3 | 0 | 40 |
| kubernetes/kubernetes | 101 | 51 | 13 | 0 | 0 | 0 | 37 |
| pandas-dev/pandas | 57 | 32 | 5 | 0 | 4 | 3 | 13 |
| react/react | 45 | 14 | 0 | 0 | 0 | 0 | 31 |
| microsoft/TypeScript | 137 | 85 | 12 | 0 | 0 | 2 | 38 |
| microsoft/vscode | 66 | 24 | 2 | 10 | 0 | 0 | 30 |
| tensorflow/tensorflow | 46 | 41 | 0 | 0 | 0 | 0 | 5 |
| nodejs/node | 57 | 0 | 9 | 0 | 6 | 1 | 41 |
| **Pooled** | **680** | **323** | **46** | **13** | **13** | **6** | **279** |

- **Categorized total:** 401 of 680 labeled (59.0%). Bug is 80.5% of
  categorized issues.
- **Final class set (≥25-example rule):** bug (323) + feature (46) =
  **369 training rows** (295 train / 74 test, stratified 80/20, seed 42).
- **Dropped classes:** performance 13, documentation 13, question 6 —
  reported with counts, never invented.
- **Excluded:** 279 labeled issues carry no category label.
- **Training rows per repo:** TypeScript 97, rust 81, kubernetes 64,
  tensorflow 41, pandas 37, vscode 26, react 14, nodejs 9,
  **next.js 0** — all 47 of its labeled issues are performance (3) or
  carry no category label (44).
- **Feature sources:** kubernetes `kind/feature` 13, TypeScript
  `Suggestion` 10 net new + `Possible Improvement` 2, nodejs
  `feature request` 9, pandas `Enhancement` 5, rust `C-enhancement` 5,
  vscode `feature-request` 2. Documentation: nodejs `doc` 6, pandas
  `Docs` 4, rust 3. Question: pandas `Needs Discussion` 3, TypeScript
  `Discussion` 2, nodejs `discuss` 1. Performance: vscode `perf` 10,
  next.js `Performance` 3. tensorflow `type:docs-bug` (11 issues) trains
  as bug — all 11 also carry `type:bug`, so the priority rule already
  handles them; no re-mapping was made.

### Amendment (2026-11-30, plan §12 item 6)

The live fetch verified the planner's expected 3-class outcome false:
under the original ≥50-example rule only bug (323) survived, and
`train_classifier` raised `ValueError: needs samples of at least 2
classes`. The plan was amended instead of the data: (a) threshold
50 → 25 — feature at 46 clears it with margin while performance /
documentation / question at 13/13/6 do not; (b) mapping extended by one
documented rule — TypeScript `Suggestion` (exact match only) →
feature, the repo's genuine feature-request label: 11 issues carry it,
10 net new (1 already feature via `Possible Improvement`), so feature
is 46. Exact-match `suggestion` appears in no other repo's fetched
data, so the rule cannot misfire on rust's `a-suggestion-diagnostics` /
`d-invalid-suggestion` labels. No deeper paging, no invented labels.

### Team suggestion (transparent label rule, not a model output)

Team coverage = **55.3%** (204 of 369 training issues carry an area
label; the rest fall back to the repo default team). Coverage by repo:
rust 98.8% (80/81), kubernetes 90.6% (58/64), TypeScript 54.6% (53/97),
pandas 29.7% (11/37), vscode 7.7% (2/26 — `terminal`, `linux`),
react 0%, tensorflow 0%, nodejs 0%. Most common suggested teams:
TypeScript Core (44), TensorFlow Core (41), Compiler Team (32),
Pandas Core (26), VS Code Core (24), Scheduling SIG (15), React Core
(14), Api Machinery SIG (11), LLVM (10), Api (10), Node.js Core (9).

Area-label patterns actually observed in the fetched data for the three
repos the brief left undocumented: vscode area-like labels are
`editor-gpu`, `agents-window`, `containers`, `workbench-diagnostics`
(the plan's area set matched only `terminal` / `linux`); tensorflow's
are `comp:*` (`comp:ops` 24, `comp:gpu` 4, `comp:lite` 3 — none of the
plan's assumed `keras` / `tfdata` labels appear); nodejs's are
`v8 engine`, `windows`, `repl`, `util`, `worker` (none of the plan's
assumed `http` / `fs` / `stream` labels appear). No re-mapping was made
without a plan change; the 0% coverage for tensorflow and nodejs is
reported as found.

### Processed files (frozen set, plan §4)

`data/processed/` holds exactly 6 files: `data_source.json`
(fetch record + per-repo log + headline results), `issues.csv`
(369 rows, one per training issue, with `split`),
`metrics.csv` (per-class precision/recall/F1/support + accuracy and
macro-F1), `calibration.csv` (10 equal-width bins),
`confusion_matrix.csv` (rows = true class, columns = predicted class),
`predictions.csv` (74 rows, one per held-out test issue). No serialized
model file is committed; the app and notebook retrain in-memory from
`issues.csv`.

### Synthetic fallback

Not used — the live API fetch succeeded. No `*_synthetic.json` files
exist in `data/raw/`. The fallback (seed 42, ~900 template tickets,
5 categories) is implemented in `src/data_pipeline.py --synthetic` for
contingency only; if ever used it writes clearly-marked
`*_synthetic.json` files, never overwrites real raws, and
`data_source.json` records `synthetic: true` + `seed: 42`.

## Commit rule for data files

- Small raw data IS committed: files under 1 MB each (under 5 MB per day
  folder) are part of the deliverable — `.gitignore` must NOT exclude
  `data/`. Anything larger must be `.gitignore`d and regenerated by the
  pipeline; record how to re-fetch it here.
- Raw files here: 9 files, 1,542,711 bytes total, largest 319,860 bytes —
  all under 1 MB. Day folder total is under 5 MB. Re-fetch with
  `python -m src.data_pipeline --live` (needs core quota ≥ 45) or rebuild
  processed data from the committed cache with
  `python -m src.data_pipeline --offline` (no network).
- Only `data/raw/*_synthetic.json` is git-ignored.

## Manual validation (one metric, by hand)

Tester hand-check (recorded in `test_report.md`): one class's precision
recomputed by hand from `confusion_matrix.csv` (true positives ÷ column
total). Coder's check for reference — feature precision:
TP = 5, column total = 2 + 5 = 7, so 5/7 = 0.7143, matching
`metrics.csv` (0.7142857...). The notebook reproduces this check.

## Versions used for this build

Python 3.12.3; pandas 3.1.1, numpy 2.5.5, matplotlib 3.11.2,
scikit-learn 1.9.1, scipy 1.18.1, streamlit 1.67.0, requests 2.34.2,
pytest 9.2.0, pytest-cov 7.1.0, jupyter 1.1.1, nbformat 5.11.1.
All pinned in `requirements.txt`.
